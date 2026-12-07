import base64
import hashlib
import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import sessionmaker

from app.core import config
from app.models.mobile_auth_code import MobileAuthCode
from app.models.mobile_session import MobileSession
from app.core.mobile_tokens import token_hash


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def test_mobile_code_exchange_refresh_rotation_and_revocation(client, engine, users, monkeypatch):
    monkeypatch.setattr(config.settings, "mobile_token_secret", "test-mobile-signing-secret-which-is-long-enough")
    verifier = secrets.token_urlsafe(32)
    challenge = _pkce_challenge(verifier)
    raw_code = secrets.token_urlsafe(48)

    Session = sessionmaker(bind=engine)
    with Session() as db:
        db.add(MobileAuthCode(
            user_id=users.alice,
            code_hash=token_hash(raw_code),
            code_challenge=challenge,
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        ))
        db.commit()

    exchange = client.post(
        "/api/v1/auth/mobile/exchange",
        json={"code": raw_code, "code_verifier": verifier},
    )
    assert exchange.status_code == 200, exchange.text
    first = exchange.json()
    assert first["token_type"] == "Bearer"
    assert first["expires_in"] == 900
    assert first["user"]["id"] == users.alice

    whoami = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {first['access_token']}"},
    )
    assert whoami.status_code == 200
    assert whoami.json()["id"] == users.alice

    replay = client.post(
        "/api/v1/auth/mobile/exchange",
        json={"code": raw_code, "code_verifier": verifier},
    )
    assert replay.status_code == 400

    rotated = client.post(
        "/api/v1/auth/mobile/refresh",
        json={"refresh_token": first["refresh_token"]},
    )
    assert rotated.status_code == 200, rotated.text
    second = rotated.json()
    assert second["refresh_token"] != first["refresh_token"]

    old_refresh_replay = client.post(
        "/api/v1/auth/mobile/refresh",
        json={"refresh_token": first["refresh_token"]},
    )
    assert old_refresh_replay.status_code == 401

    logout = client.post(
        "/api/v1/auth/mobile/logout",
        json={"refresh_token": second["refresh_token"]},
    )
    assert logout.status_code == 200

    revoked_access = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {second['access_token']}"},
    )
    assert revoked_access.status_code == 401


def test_mobile_code_rejects_wrong_pkce_verifier(client, engine, users, monkeypatch):
    monkeypatch.setattr(config.settings, "mobile_token_secret", "test-mobile-signing-secret-which-is-long-enough")
    verifier = secrets.token_urlsafe(32)
    raw_code = secrets.token_urlsafe(48)

    Session = sessionmaker(bind=engine)
    with Session() as db:
        db.add(MobileAuthCode(
            user_id=users.alice,
            code_hash=token_hash(raw_code),
            code_challenge=_pkce_challenge(verifier),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=2),
        ))
        db.commit()

    response = client.post(
        "/api/v1/auth/mobile/exchange",
        json={"code": raw_code, "code_verifier": secrets.token_urlsafe(32)},
    )
    assert response.status_code == 400

import base64
import hashlib
import hmac
import json
import secrets
import time

from app.core.config import settings


ACCESS_TOKEN_TTL_SECONDS = 15 * 60


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def require_mobile_token_secret() -> str:
    secret = settings.mobile_token_secret
    if len(secret) < 32:
        raise RuntimeError("MOBILE_TOKEN_SECRET must contain at least 32 characters")
    if secret == settings.session_secret_key:
        raise RuntimeError("MOBILE_TOKEN_SECRET must be different from SESSION_SECRET_KEY")
    return secret


def new_opaque_token() -> str:
    return secrets.token_urlsafe(48)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: int, session_id: int) -> str:
    secret = require_mobile_token_secret()
    header = _b64url(b'{"alg":"HS256","typ":"JWT"}')
    payload = _b64url(json.dumps({
        "sub": user_id,
        "sid": session_id,
        "exp": int(time.time()) + ACCESS_TOKEN_TTL_SECONDS,
        "typ": "access",
    }, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url(signature)}"


def verify_access_token(token: str) -> dict:
    secret = require_mobile_token_secret()
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed access token")
    signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
    expected = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    supplied = _b64url_decode(parts[2])
    if not hmac.compare_digest(expected, supplied):
        raise ValueError("Invalid access token signature")
    header = json.loads(_b64url_decode(parts[0]))
    payload = json.loads(_b64url_decode(parts[1]))
    if header != {"alg": "HS256", "typ": "JWT"}:
        raise ValueError("Invalid access token header")
    if payload.get("typ") != "access" or int(payload.get("exp", 0)) <= int(time.time()):
        raise ValueError("Expired or invalid access token")
    if not isinstance(payload.get("sub"), int) or not isinstance(payload.get("sid"), int):
        raise ValueError("Invalid access token claims")
    return payload

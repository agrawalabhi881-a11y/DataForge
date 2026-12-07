import base64
import hashlib
import hmac
import re
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.mobile_tokens import (
    ACCESS_TOKEN_TTL_SECONDS,
    create_access_token,
    new_opaque_token,
    require_mobile_token_secret,
    token_hash,
)
from app.core.security import get_current_user, oauth
from app.database.session import get_db
from app.models.mobile_auth_code import MobileAuthCode
from app.models.mobile_session import MobileSession
from app.models.user import User
from app.schemas.mobile_auth import (
    MobileCodeExchange,
    MobileLogoutRequest,
    MobileRefreshRequest,
    MobileTokenResponse,
)
from app.schemas.user import UserOut
from app.services.user_service import AccountConflictError, get_or_create_google_user

router = APIRouter(prefix="/auth", tags=["Auth"])
MOBILE_AUTH_CODE_TTL_SECONDS = 120
MOBILE_REFRESH_TTL_DAYS = 30


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _pkce_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _issue_mobile_tokens(db: Session, user: User, mobile_session: MobileSession) -> MobileTokenResponse:
    access_token = create_access_token(user.id, mobile_session.id)
    refresh_token = new_opaque_token()
    mobile_session.refresh_token_hash = token_hash(refresh_token)
    mobile_session.expires_at = _utcnow() + timedelta(days=MOBILE_REFRESH_TTL_DAYS)
    db.commit()
    return MobileTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_TTL_SECONDS,
        user=UserOut.model_validate(user),
    )


@router.get("/google/login", summary="Start Google login (open this in the browser)")
async def google_login(request: Request):
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "Google login is not configured",
        )
    return await oauth.google.authorize_redirect(request, settings.google_redirect_uri)


@router.get("/mobile/google/login", include_in_schema=True, summary="Start Google sign-in for the Android app")
async def mobile_google_login(
    request: Request,
    code_challenge: str,
    state: str,
):
    if not settings.google_client_id or not settings.google_client_secret:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Google login is not configured")
    if len(settings.mobile_token_secret) < 32:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Mobile authentication is not configured")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", code_challenge):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid PKCE code challenge")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43,128}", state):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Invalid OAuth state")
    request.session["mobile_oauth"] = {
        "code_challenge": code_challenge,
        "state": state,
    }
    return await oauth.google.authorize_redirect(request, settings.google_redirect_uri)


@router.get("/google/callback", include_in_schema=False)
async def google_callback(request: Request, db: Session = Depends(get_db)):
    mobile_oauth = request.session.get("mobile_oauth")

    # Replayed browser callbacks must not create a second login or mobile code.
    if request.session.get("user_id") and not mobile_oauth:
        destination = settings.post_login_redirect or f"{settings.frontend_url.rstrip('/')}/auth/callback"
        return RedirectResponse(destination)

    try:
        token = await oauth.google.authorize_access_token(request)
    except Exception:
        import logging
        logging.exception("Google OAuth token exchange failed")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Google login failed")

    info = token.get("userinfo") or {}
    if not info.get("sub") or not info.get("email"):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Google did not return an email")
    if not info.get("email_verified"):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Google email is not verified")

    try:
        user = get_or_create_google_user(
            db,
            google_id=info["sub"],
            email=info["email"],
            name=info.get("name") or info["email"],
            picture=info.get("picture"),
        )
    except AccountConflictError:
        raise HTTPException(status.HTTP_409_CONFLICT, "Email belongs to a different account")

    request.session.clear()
    request.session["user_id"] = user.id

    if mobile_oauth:
        request.session.pop("mobile_oauth", None)
        raw_code = new_opaque_token()
        db.add(MobileAuthCode(
            user_id=user.id,
            code_hash=token_hash(raw_code),
            code_challenge=mobile_oauth["code_challenge"],
            expires_at=_utcnow() + timedelta(seconds=MOBILE_AUTH_CODE_TTL_SECONDS),
        ))
        db.commit()
        callback = settings.mobile_redirect_uri
        separator = "&" if "?" in callback else "?"
        return RedirectResponse(
            callback + separator + urlencode({"code": raw_code, "state": mobile_oauth["state"]})
        )

    destination = settings.post_login_redirect or f"{settings.frontend_url.rstrip('/')}/auth/callback"
    return RedirectResponse(destination)


@router.post("/mobile/exchange", response_model=MobileTokenResponse, summary="Exchange a one-time OAuth code for mobile tokens")
def mobile_exchange(payload: MobileCodeExchange, db: Session = Depends(get_db)):
    try:
        require_mobile_token_secret()
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))

    auth_code = (
        db.query(MobileAuthCode)
        .filter(MobileAuthCode.code_hash == token_hash(payload.code))
        .with_for_update()
        .first()
    )
    now = _utcnow()
    if (
        auth_code is None
        or auth_code.consumed_at is not None
        or auth_code.expires_at <= now
        or not hmac.compare_digest(auth_code.code_challenge, _pkce_challenge(payload.code_verifier))
    ):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Authorization code is invalid, expired, or already used")

    auth_code.consumed_at = now
    user = db.get(User, auth_code.user_id)
    if user is None:
        db.rollback()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account no longer exists")

    refresh_token = new_opaque_token()
    mobile_session = MobileSession(
        user_id=user.id,
        refresh_token_hash=token_hash(refresh_token),
        expires_at=now + timedelta(days=MOBILE_REFRESH_TTL_DAYS),
    )
    db.add(mobile_session)
    db.flush()
    # Commit the one-time code consumption and session creation atomically.
    access_token = create_access_token(user.id, mobile_session.id)
    db.commit()
    return MobileTokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=ACCESS_TOKEN_TTL_SECONDS,
        user=UserOut.model_validate(user),
    )


@router.post("/mobile/refresh", response_model=MobileTokenResponse, summary="Rotate a mobile refresh token")
def mobile_refresh(payload: MobileRefreshRequest, db: Session = Depends(get_db)):
    try:
        require_mobile_token_secret()
    except RuntimeError as exc:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(exc))
    mobile_session = (
        db.query(MobileSession)
        .filter(MobileSession.refresh_token_hash == token_hash(payload.refresh_token))
        .with_for_update()
        .first()
    )
    now = _utcnow()
    if mobile_session is None or mobile_session.revoked_at is not None or mobile_session.expires_at <= now:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token is invalid or expired")
    user = db.get(User, mobile_session.user_id)
    if user is None:
        db.rollback()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Account no longer exists")
    return _issue_mobile_tokens(db, user, mobile_session)


@router.post("/mobile/logout", summary="Revoke a mobile session")
def mobile_logout(payload: MobileLogoutRequest, db: Session = Depends(get_db)):
    mobile_session = (
        db.query(MobileSession)
        .filter(MobileSession.refresh_token_hash == token_hash(payload.refresh_token))
        .with_for_update()
        .first()
    )
    if mobile_session and mobile_session.revoked_at is None:
        mobile_session.revoked_at = _utcnow()
        db.commit()
    return {"message": "Signed out"}


@router.get("/me", response_model=UserOut, summary="Who is logged in?")
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout", summary="Log out")
def logout(request: Request):
    request.session.clear()
    return {"message": "Logged out"}

from datetime import datetime, timezone

from authlib.integrations.starlette_client import OAuth
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.mobile_tokens import verify_access_token
from app.database.session import get_db
from app.models.mobile_session import MobileSession
from app.models.user import User

# Google OAuth client (OpenID Connect)
oauth = OAuth()
oauth.register(
    name="google",
    client_id=settings.google_client_id,
    client_secret=settings.google_client_secret,
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile"},
)


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authenticate existing browser sessions or revocable mobile bearer tokens."""
    authorization = request.headers.get("authorization", "")
    if authorization:
        scheme, _, credential = authorization.partition(" ")
        if scheme.lower() != "bearer" or not credential:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid authorization header")
        try:
            claims = verify_access_token(credential)
        except (ValueError, RuntimeError, TypeError):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired access token")
        mobile_session = db.get(MobileSession, claims["sid"])
        if (
            mobile_session is None
            or mobile_session.user_id != claims["sub"]
            or mobile_session.revoked_at is not None
            or mobile_session.expires_at <= datetime.now(timezone.utc)
        ):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Mobile session is no longer active")
        user = db.get(User, claims["sub"])
        if user is None:
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
        return user

    user_id = request.session.get("user_id")
    if not user_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")

    user = db.get(User, user_id)
    if user is None:
        request.session.clear()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Not authenticated")
    return user

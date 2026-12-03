import asyncio
import logging
import smtplib
from email.message import EmailMessage

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.core.security import get_current_user
from app.models.user import User
from app.schemas.feedback import FeedbackCreate


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/feedback", tags=["Feedback"])


def _send_feedback_email(*, category: str, message: str, sender_name: str, sender_email: str) -> None:
    from_email = settings.smtp_from_email or settings.smtp_username
    if not all((settings.smtp_host, settings.smtp_username, settings.smtp_password, from_email, settings.feedback_to_email)):
        raise RuntimeError("Feedback email delivery is not configured")

    email = EmailMessage()
    email["Subject"] = f"DataForge feedback: {category.replace('_', ' ').title()}"
    email["From"] = from_email
    email["To"] = settings.feedback_to_email
    email["Reply-To"] = sender_email
    email.set_content(
        "A user submitted feedback through DataForge.\n\n"
        f"Name: {sender_name}\n"
        f"Email: {sender_email}\n"
        f"Category: {category}\n\n"
        "Feedback:\n"
        f"{message}\n"
    )

    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20) as server:
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(email)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as server:
            server.ehlo()
            server.starttls()
            server.ehlo()
            server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(email)


@router.post("", status_code=status.HTTP_202_ACCEPTED, summary="Send feedback to the DataForge team")
async def submit_feedback(
    payload: FeedbackCreate,
    user: User = Depends(get_current_user),
):
    if not all((
        settings.smtp_host,
        settings.smtp_username,
        settings.smtp_password,
        settings.smtp_from_email or settings.smtp_username,
        settings.feedback_to_email,
    )):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Feedback email is not configured yet. Please try again later.",
        )

    try:
        await asyncio.to_thread(
            _send_feedback_email,
            category=payload.category,
            message=payload.message.strip(),
            sender_name=user.name,
            sender_email=user.email,
        )
    except Exception:
        logger.exception("DataForge feedback email delivery failed")
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="We could not deliver your feedback email. Please try again later.",
        )

    return {"message": "Feedback delivered successfully."}

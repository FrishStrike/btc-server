import aiosmtplib
import structlog
from email.mime.text import MIMEText

from app.core.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()


class EmailService:
    async def send(self, to: str, subject: str, body: str) -> None:
        message = MIMEText(body, "plain", "utf-8")
        message["From"] = settings.smtp_from
        message["To"] = to
        message["Subject"] = subject

        try:
            await aiosmtplib.send(
                message,
                hostname=settings.smtp_host,
                port=settings.smtp_port,
                username=settings.smtp_user,
                password=settings.smtp_password,
                start_tls=True,
            )
            logger.info("email.sent", to=to, subject=subject)
        except aiosmtplib.SMTPException as exc:
            logger.error("email.failed", to=to, error=str(exc))
            raise

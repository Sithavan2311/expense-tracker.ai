import asyncio
import html
import smtplib
from email.message import EmailMessage
from urllib.parse import quote

from app.core.config import get_settings
from app.core.logging import logger


class EmailService:
    """Async wrapper around stdlib SMTP for transactional security emails."""

    @staticmethod
    def _send_sync(message: EmailMessage) -> None:
        settings = get_settings()
        with smtplib.SMTP(
            settings.SMTP_HOST,
            settings.SMTP_PORT,
            timeout=settings.SMTP_TIMEOUT_SECONDS,
        ) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            if settings.SMTP_USERNAME and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
            server.send_message(message)

    @classmethod
    async def send_password_reset_email(
        cls,
        *,
        to_email: str,
        full_name: str,
        reset_token: str,
    ) -> bool:
        """
        Send a password reset link if SMTP_HOST is configured.
        Returns True if delivered, False if skipped or delivery failed.
        """
        settings = get_settings()
        if not settings.SMTP_HOST.strip():
            return False

        base_url = settings.FRONTEND_URL.rstrip('/')
        reset_link = f'{base_url}/reset-password?token={quote(reset_token, safe="")}'
        greeting = full_name.strip() or 'there'
        safe_greeting = html.escape(greeting)
        safe_link = html.escape(reset_link, quote=True)

        msg = EmailMessage()
        msg['Subject'] = 'Reset Your Expense Tracker Password'
        msg['From'] = settings.SMTP_FROM_EMAIL
        msg['To'] = to_email
        msg.set_content(
            f'Hi {greeting},\n\n'
            'We received a request to reset your Expense Tracker password.\n'
            f'Open this link within 15 minutes to choose a new password:\n{reset_link}\n\n'
            'If you did not request this change, you can safely ignore this email.\n'
        )
        msg.add_alternative(
            f'<p>Hi {safe_greeting},</p>'
            '<p>We received a request to reset your Expense Tracker password.</p>'
            f'<p><a href="{safe_link}">Reset Password</a> (valid for 15 minutes)</p>'
            '<p>If you did not request this change, you can safely ignore this email.</p>',
            subtype='html',
        )

        try:
            await asyncio.to_thread(cls._send_sync, msg)
            logger.info('Password reset email dispatched via SMTP host=%s', settings.SMTP_HOST)
            return True
        except (smtplib.SMTPException, OSError, TimeoutError) as exc:
            logger.warning('SMTP password reset delivery failed (%s).', type(exc).__name__)
            return False

"""Resend email sender for verification codes."""

import base64
import logging

import httpx
from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment

_RESEND_API_URL = "https://api.resend.com/emails"

LOGGER = logging.getLogger(__name__)


class EmailSendError(Exception):
    """Error raised when sending an email fails."""


class ResendEmailSender(EmailSender):
    """Email sender backed by the Resend API."""

    def __init__(self, *, api_key: str, from_email: EmailAddress) -> None:
        """Constructor."""
        self._api_key = api_key
        self._from_email = from_email

    async def send_email(
        self,
        email_address: EmailAddress,
        verification_code: VerificationCodePlain,
    ) -> None:
        """Send a verification email through Resend."""
        code = verification_code.code_raw
        payload: dict[str, object] = {
            "from": str(self._from_email),
            "to": [str(email_address)],
            "subject": "Verify your Thrive email address",
            "html": (
                "<p>Your Thrive email verification code is:</p>"
                f"<p><strong>{code}</strong></p>"
                "<p>This code expires in 15 minutes.</p>"
            ),
        }

        await self._post(email_address, payload)

    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        """Send a message with files attached through Resend."""
        payload: dict[str, object] = {
            "from": str(self._from_email),
            "to": [str(email_address)],
            "subject": subject,
            "html": html_body,
        }
        if len(attachments) > 0:
            payload["attachments"] = [
                {
                    "filename": attachment.file_name,
                    "content": base64.b64encode(attachment.text.encode()).decode(),
                }
                for attachment in attachments
            ]
        await self._post(email_address, payload)

    async def _post(
        self, email_address: EmailAddress, payload: dict[str, object]
    ) -> None:
        """Hand a message to Resend, and fail if it doesn't take it."""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                _RESEND_API_URL,
                headers={
                    "Authorization": f"Bearer {self._api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )

        if response.status_code >= 400:
            LOGGER.warning(
                "Resend rejected email from %s to %s with status %s: %s",
                self._from_email,
                email_address,
                response.status_code,
                response.text,
            )
            raise EmailSendError(
                f"Resend API returned {response.status_code}: {response.text}"
            )

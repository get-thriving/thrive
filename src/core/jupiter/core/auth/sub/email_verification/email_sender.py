"""Email sender for verification codes and the other mail Thrive sends."""

from abc import ABC, abstractmethod

from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment


class EmailSender(ABC):
    """Sends the emails Thrive sends."""

    @abstractmethod
    async def send_email(
        self,
        email_address: EmailAddress,
        verification_code: VerificationCodePlain,
    ) -> None:
        """Send a verification email to the given address."""

    @abstractmethod
    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        """Send a message to the given address, with files attached.

        The body is HTML, so whatever it quotes from a person has to be escaped
        by whoever writes it.
        """

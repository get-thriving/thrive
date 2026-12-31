"""An email sender that keeps what it was asked to send, for tests to read."""

from dataclasses import dataclass, field

from jupiter.core.auth.sub.email_verification.email_sender import EmailSender
from jupiter.core.auth.sub.email_verification.verification_code_plain import (
    VerificationCodePlain,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.email_attachment import EmailAttachment


@dataclass(frozen=True)
class RecordedVerificationEmail:
    """A verification code that would have been emailed."""

    email_address: EmailAddress
    verification_code: VerificationCodePlain


@dataclass(frozen=True)
class RecordedMessage:
    """A message that would have been emailed."""

    email_address: EmailAddress
    subject: str
    html_body: str
    attachments: list[EmailAttachment]


@dataclass
class RecordingEmailSender(EmailSender):
    """Sends nothing, and keeps everything it was asked to send."""

    verification_emails: list[RecordedVerificationEmail] = field(default_factory=list)
    messages: list[RecordedMessage] = field(default_factory=list)

    async def send_email(
        self,
        email_address: EmailAddress,
        verification_code: VerificationCodePlain,
    ) -> None:
        """Keep the verification code."""
        self.verification_emails.append(
            RecordedVerificationEmail(email_address, verification_code)
        )

    async def send_message(
        self,
        email_address: EmailAddress,
        subject: str,
        html_body: str,
        attachments: list[EmailAttachment],
    ) -> None:
        """Keep the message."""
        self.messages.append(
            RecordedMessage(email_address, subject, html_body, list(attachments))
        )

    def messages_to(self, email_address: EmailAddress) -> list[RecordedMessage]:
        """The messages for an address, oldest first."""
        return [m for m in self.messages if m.email_address == email_address]

"""An email that was sent, as the no-op email sender kept it."""

from jupiter.core.auth.sub.email_verification.sent_message_attachment import (
    SentMessageAttachment,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.framework.value import CompositeValue, value


@value
class SentMessage(CompositeValue):
    """What the no-op email sender was asked to send, for the tests to read back."""

    email_address: EmailAddress
    subject: str
    html_body: str
    attachments: list[SentMessageAttachment]

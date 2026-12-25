"""Tests for a message an email sender sent."""

from jupiter.core.auth.sub.email_verification.sent_message import SentMessage
from jupiter.core.auth.sub.email_verification.sent_message_attachment import (
    SentMessageAttachment,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.realm.realm import WebRealm


def test_a_message_goes_to_the_web_and_back() -> None:
    """With its address, subject, body and attachments."""
    message = SentMessage(
        email_address=EmailAddress("ada@example.com"),
        subject="Your license",
        html_body="<p>Here it is</p>",
        attachments=[SentMessageAttachment(file_name="license.txt", text="THRIVE-1")],
    )

    encoded = encoded_in(message, WebRealm)

    assert isinstance(encoded, dict)
    assert encoded["email_address"] == "ada@example.com"
    assert encoded["attachments"] == [{"file_name": "license.txt", "text": "THRIVE-1"}]
    assert decoded_in(SentMessage, encoded, WebRealm) == message

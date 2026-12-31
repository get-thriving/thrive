"""Tests for a file attached to a sent message."""

from jupiter.core.auth.sub.email_verification.sent_message_attachment import (
    SentMessageAttachment,
)
from jupiter.core.testing.codecs import decoded_in, encoded_in
from jupiter.framework.realm.realm import WebRealm


def test_an_attachment_goes_to_the_web_and_back() -> None:
    """Its file name and text."""
    attachment = SentMessageAttachment(file_name="license.txt", text="THRIVE-1")

    assert encoded_in(attachment, WebRealm) == {
        "file_name": "license.txt",
        "text": "THRIVE-1",
    }
    assert (
        decoded_in(SentMessageAttachment, encoded_in(attachment, WebRealm), WebRealm)
        == attachment
    )

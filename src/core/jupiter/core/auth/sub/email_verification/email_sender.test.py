"""Tests for what a sender of emails must do."""

from jupiter.core.auth.sub.email_verification.email_sender import EmailSender


def test_an_email_sender_sends_codes_and_messages() -> None:
    """Verification codes, and messages with files attached."""
    assert EmailSender.__abstractmethods__ == {"send_email", "send_message"}

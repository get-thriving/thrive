"""Tests for a file attached to an email."""

from jupiter.core.common.email_attachment import EmailAttachment
from jupiter.core.testing.codecs import stored, stored_and_read_back
from jupiter.framework.realm.realm import DatabaseRealm, WebRealm, allowed_in_realm


def test_goes_to_the_database_and_back() -> None:
    """The name of the file and its text."""
    attachment = EmailAttachment(file_name="license.txt", text="Signed.")

    assert stored(attachment) == {"file_name": "license.txt", "text": "Signed."}
    assert stored_and_read_back(attachment) == attachment


def test_is_only_kept_in_the_database() -> None:
    """An attachment is never part of what the web sees."""
    assert allowed_in_realm(EmailAttachment, DatabaseRealm)
    assert not allowed_in_realm(EmailAttachment, WebRealm)

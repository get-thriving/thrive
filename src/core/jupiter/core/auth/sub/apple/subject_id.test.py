"""Tests for the Apple subject id."""

from jupiter.core.auth.sub.apple.subject_id import AppleSubjectId
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_a_subject_id_is_stored_as_its_string() -> None:
    """The database keeps the id as Apple gave it."""
    subject_id = AppleSubjectId("001234.abcdef0123456789.0123")

    assert stored(subject_id) == "001234.abcdef0123456789.0123"
    assert stored_and_read_back(subject_id) == subject_id

"""Tests for the Google subject id."""

from jupiter.core.auth.sub.google.subject_id import GoogleSubjectId
from jupiter.core.testing.codecs import stored, stored_and_read_back


def test_a_subject_id_is_stored_as_its_string() -> None:
    """The database keeps the id as Google gave it."""
    subject_id = GoogleSubjectId("110169484474386276334")

    assert stored(subject_id) == "110169484474386276334"
    assert stored_and_read_back(subject_id) == subject_id

"""Tests for where a stored image came from."""

from jupiter.core.common.sub.images.sub.image.image_source import ImageSource
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_an_image_is_uploaded_or_comes_from_google() -> None:
    """And goes to the database and back as such."""
    assert [source.value for source in ImageSource] == ["uploaded", "google"]
    assert read(ImageSource, "google") is ImageSource.GOOGLE
    assert stored_and_read_back(ImageSource.UPLOADED) is ImageSource.UPLOADED

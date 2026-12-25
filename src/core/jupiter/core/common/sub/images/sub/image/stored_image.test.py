"""Tests for an image as it sits in the store."""

import dataclasses

import pytest
from jupiter.core.common.sub.images.sub.image.image_content_type import ImageContentType
from jupiter.core.common.sub.images.sub.image.stored_image import StoredImage


def test_a_stored_image_is_its_bytes_and_their_type() -> None:
    """Equal when both are, and never changed."""
    image = StoredImage(b"abc", ImageContentType.WEBP)

    assert image == StoredImage(b"abc", ImageContentType.WEBP)
    assert image != StoredImage(b"abd", ImageContentType.WEBP)
    with pytest.raises(dataclasses.FrozenInstanceError):
        image.content = b"other"  # type: ignore[misc]

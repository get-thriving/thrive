"""Tests for what the store knows about an image."""

import dataclasses

import pytest
from jupiter.core.common.sub.images.sub.image.image_path import ImagePath
from jupiter.core.common.sub.images.sub.image.stored_image_info import StoredImageInfo
from jupiter.framework.base.timestamp import Timestamp


def test_the_info_of_an_image_is_its_path_size_and_age() -> None:
    """Equal when all are, and never changed."""
    info = StoredImageInfo(ImagePath("a.webp"), 3, Timestamp.from_unix_timestamp(0))

    assert info == StoredImageInfo(
        ImagePath("a.webp"), 3, Timestamp.from_unix_timestamp(0)
    )
    assert info != StoredImageInfo(
        ImagePath("b.webp"), 3, Timestamp.from_unix_timestamp(0)
    )
    with pytest.raises(dataclasses.FrozenInstanceError):
        info.size_in_bytes = 4  # type: ignore[misc]

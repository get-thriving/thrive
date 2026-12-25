"""Tests for what a stored image is used for."""

from jupiter.core.common.sub.images.sub.image.image_purpose import ImagePurpose
from jupiter.core.testing.codecs import read, stored_and_read_back


def test_images_are_avatars_for_now() -> None:
    """Each purpose is a namespace of its own in the store."""
    assert [purpose.value for purpose in ImagePurpose] == ["avatars"]
    assert read(ImagePurpose, "avatars") is ImagePurpose.AVATARS
    assert stored_and_read_back(ImagePurpose.AVATARS) is ImagePurpose.AVATARS

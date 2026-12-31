"""Tests for the content type of a stored image."""

import pytest
from jupiter.core.common.sub.images.sub.image.image_content_type import ImageContentType
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_the_store_holds_webp_images() -> None:
    """The format the images are normalised to."""
    assert [content_type.value for content_type in ImageContentType] == ["image/webp"]
    assert read(ImageContentType, "image/webp") is ImageContentType.WEBP
    assert stored_and_read_back(ImageContentType.WEBP) is ImageContentType.WEBP


def test_a_content_type_has_a_file_extension() -> None:
    """And is found from it."""
    assert ImageContentType.WEBP.file_extension == "webp"
    assert ImageContentType.from_file_extension("webp") is ImageContentType.WEBP


def test_an_unknown_file_extension_has_no_content_type() -> None:
    """The store holds nothing else."""
    with pytest.raises(
        InputValidationError, match="Unknown image file extension 'png'"
    ):
        ImageContentType.from_file_extension("png")

"""Tests for the hash of the bytes of a stored image."""

import pytest
from jupiter.core.common.sub.images.sub.image.image_content_hash import ImageContentHash
from jupiter.core.testing.codecs import read, stored_and_read_back
from jupiter.framework.errors import InputValidationError

_EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"


def test_the_hash_is_the_sha256_of_the_bytes() -> None:
    """In hex."""
    assert str(ImageContentHash.from_content(b"")) == _EMPTY_SHA256
    assert ImageContentHash.from_content(b"a") != ImageContentHash.from_content(b"b")


@pytest.mark.parametrize("bad", ["", "abc", _EMPTY_SHA256.upper(), _EMPTY_SHA256 + "0"])
def test_only_a_sha256_in_lowercase_hex_is_a_hash(bad: str) -> None:
    """Anything else is refused."""
    with pytest.raises(InputValidationError, match="SHA-256"):
        ImageContentHash(bad)


def test_a_hash_goes_to_the_database_and_back() -> None:
    """As its hex."""
    content_hash = ImageContentHash(_EMPTY_SHA256)

    assert read(ImageContentHash, _EMPTY_SHA256) == content_hash
    assert stored_and_read_back(content_hash) == content_hash

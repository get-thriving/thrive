"""Tests for a link to serve an image from."""

from jupiter.core.common.sub.images.sub.image.image_link import ImageLink
from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.framework.base.timestamp import Timestamp


def test_a_link_goes_to_the_database_and_back() -> None:
    """With or without a time it expires at."""
    forever = ImageLink(url=ImageUrl("https://example.com/a.webp"), expires_at=None)
    signed = ImageLink(
        url=ImageUrl("https://example.com/b.webp"),
        expires_at=Timestamp.from_unix_timestamp(1_800_000_000),
    )

    assert stored_and_read_back(forever) == forever
    assert stored_and_read_back(signed) == signed

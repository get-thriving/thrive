"""Tests for the images domain."""

import pytest
from jupiter.core.common.sub.images.root import ImageDomain, ImageDomainNotFoundError
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.storage.repository import EntityNotFoundError


def test_the_images_domain_is_never_made_by_hand() -> None:
    """The migrations make the one there is."""
    with pytest.raises(RuntimeError, match="should never be created directly"):
        ImageDomain.new_image_domain(make_domain_context())


def test_a_missing_domain_is_an_entity_not_found() -> None:
    """So the WebAPI answers it with a 404."""
    assert issubclass(ImageDomainNotFoundError, EntityNotFoundError)

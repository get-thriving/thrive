"""Tests for the store images live in."""

from pathlib import Path

from jupiter.core.common.sub.images.image_store import ImageNotFoundError, ImageStore
from jupiter.core.common.sub.images.impl.local import LocalImageStore
from jupiter.core.common.sub.images.impl.noop import NoOpImageStore
from jupiter.core.instance import Instance
from jupiter.framework.storage.repository import EntityNotFoundError, Repository


def test_a_missing_image_is_an_entity_not_found() -> None:
    """So the WebAPI answers it with a 404."""
    assert issubclass(ImageNotFoundError, EntityNotFoundError)


def test_the_stores_are_image_stores(tmp_path: Path) -> None:
    """And repositories, which the ports hand out."""
    assert issubclass(ImageStore, Repository)
    assert isinstance(LocalImageStore(tmp_path, Instance("Main")), ImageStore)
    assert isinstance(NoOpImageStore(), ImageStore)

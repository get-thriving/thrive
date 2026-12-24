"""A library, the root of the sample domain."""

from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsAtMostOne,
    ContainsMany,
    ContainsOne,
    IsRefId,
    RootEntity,
    create_entity_action,
    entity,
)
from jupiter.framework.testing.sample.library_card import LibraryCard
from jupiter.framework.testing.sample.room import Room
from jupiter.framework.testing.sample.shelf import Shelf


@entity
class Library(RootEntity):
    """A library, which everything else belongs to."""

    owner: str

    shelf = ContainsOne(Shelf, library_ref_id=IsRefId())
    rooms = ContainsMany(Room, library_ref_id=IsRefId())
    card = ContainsAtMostOne(LibraryCard, library_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_library(ctx: DomainContext, owner: str) -> "Library":
        """Create a library."""
        return Library._create(ctx, owner=owner)

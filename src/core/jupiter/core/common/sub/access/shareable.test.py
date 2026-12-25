"""Tests for what can be shared, and the refreshes some kinds need after."""

from typing import cast

import pytest
from jupiter.core.apps.docs.service.refresh_dir_access import RefreshDirAccessService
from jupiter.core.apps.docs.service.refresh_doc_access import RefreshDocAccessService
from jupiter.core.common.sub.access.service.refresh_access_for_entity import (
    RefreshAccessForEntityService,
)
from jupiter.core.common.sub.access.shareable import (
    ALLOWED_SHARED_ACCESS_OWNER_TYPES,
    REFRESH_ACCESS_FOR_ENTITY_SERVICES,
    refresh_domain_specific_access_for_entity,
    shareable_entity_class,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity, LeafSupportEntity
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import DomainUnitOfWork


class _Recording(RefreshAccessForEntityService):
    def __init__(self) -> None:
        self.refreshed: list[EntityId] = []

    async def refresh_for_entity(
        self, ctx: DomainContext, uow: DomainUnitOfWork, entity_ref_id: EntityId
    ) -> None:
        self.refreshed.append(entity_ref_id)


@pytest.mark.parametrize("type_name", sorted(ALLOWED_SHARED_ACCESS_OWNER_TYPES))
def test_what_can_be_shared_is_a_crown_entity(type_name: str) -> None:
    """With an owner and grants of its own, so not a support entity."""
    entity_type = concept_registry().get_entity_by_name(type_name)

    assert issubclass(entity_type, CrownEntity)
    assert not issubclass(entity_type, LeafSupportEntity)


def test_the_class_of_what_can_be_shared_is_given() -> None:
    """As a crown entity."""
    assert shareable_entity_class(
        concept_registry(), NamedEntityTag.SMART_LIST.value
    ) is concept_registry().get_entity_by_name(NamedEntityTag.SMART_LIST.value)


def test_what_cannot_be_shared_has_no_class_for_sharing() -> None:
    """Even when it is an entity."""
    with pytest.raises(InputValidationError, match="does not support shared access"):
        shareable_entity_class(concept_registry(), NamedEntityTag.EMAIL_TASK.value)


def test_support_entities_are_not_shared() -> None:
    """They go with what they are about."""
    assert NamedEntityTag.TODO_TASK.value in ALLOWED_SHARED_ACCESS_OWNER_TYPES
    assert "InboxTask" not in ALLOWED_SHARED_ACCESS_OWNER_TYPES
    assert "Note" not in ALLOWED_SHARED_ACCESS_OWNER_TYPES


def test_docs_and_dirs_refresh_their_own_hierarchy() -> None:
    """Which hangs off their parent dir, not off links."""
    assert isinstance(
        REFRESH_ACCESS_FOR_ENTITY_SERVICES[NamedEntityTag.DOC.value],
        RefreshDocAccessService,
    )
    assert isinstance(
        REFRESH_ACCESS_FOR_ENTITY_SERVICES[NamedEntityTag.DIR.value],
        RefreshDirAccessService,
    )


async def test_a_kind_with_a_refresh_is_refreshed(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """For the entity."""
    recording = _Recording()
    monkeypatch.setitem(
        cast(
            dict[str, RefreshAccessForEntityService], REFRESH_ACCESS_FOR_ENTITY_SERVICES
        ),
        NamedEntityTag.TODO_TASK.value,
        recording,
    )

    async with world.uow() as uow:
        await refresh_domain_specific_access_for_entity(
            world.domain_context(), uow, NamedEntityTag.TODO_TASK.value, EntityId("7")
        )

    assert recording.refreshed == [EntityId("7")]


async def test_a_kind_without_one_is_not(world: World) -> None:
    """Nothing happens, even for an entity that is not there."""
    async with world.uow() as uow:
        await refresh_domain_specific_access_for_entity(
            world.domain_context(), uow, NamedEntityTag.HABIT.value, EntityId("404")
        )

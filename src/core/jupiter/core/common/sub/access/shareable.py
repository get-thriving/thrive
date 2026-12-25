"""Shareable entity allowlist and domain-specific access refresh registry."""

from collections.abc import Mapping
from typing import Final, cast

from jupiter.core.apps.docs.service.refresh_dir_access import RefreshDirAccessService
from jupiter.core.apps.docs.service.refresh_doc_access import RefreshDocAccessService
from jupiter.core.common.sub.access.service.refresh_access_for_entity import (
    RefreshAccessForEntityService,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import CrownEntity
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import DomainUnitOfWork

# Allowed ``EntityLink.the_type`` values for shareable :class:`AccessGrant` owners.
ALLOWED_SHARED_ACCESS_OWNER_TYPES: Final[frozenset[str]] = frozenset(
    {
        NamedEntityTag.TODO_TASK.value,  # done #share
        NamedEntityTag.TIME_PLAN.value,  # done #share
        NamedEntityTag.TIME_PLAN_ACTIVITY.value,  # cascade from time plan only
        NamedEntityTag.SCHEDULE_STREAM.value,  # done #share
        NamedEntityTag.SCHEDULE_EVENT_IN_DAY.value,  # done #share
        NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS_BLOCK.value,  # done #share
        NamedEntityTag.HABIT.value,  # done #share
        NamedEntityTag.HABIT_STACK.value,  # done #share
        NamedEntityTag.CHORE.value,  # done #share
        NamedEntityTag.CHORE_STACK.value,  # done #share
        NamedEntityTag.BIG_PLAN.value,  # done #share
        NamedEntityTag.DOC.value,  # done #share
        NamedEntityTag.DIR.value,  # done #share
        NamedEntityTag.JOURNAL.value,  # done #share
        NamedEntityTag.VACATION.value,  # done #share
        NamedEntityTag.TRAVEL_WISH.value,  # done #share
        NamedEntityTag.SMART_LIST.value,  # done #share
        NamedEntityTag.SMART_LIST_ITEM.value,  # cascade from smart list only
        NamedEntityTag.METRIC.value,  # done #share
        NamedEntityTag.METRIC_ENTRY.value,  # cascade from metric only
        NamedEntityTag.PERSON.value,  # done #share
        NamedEntityTag.OCCASION.value,  # cascade from person only
    }
)


def shareable_entity_class(
    concept_registry: ConceptRegistry, entity_type: str
) -> type[CrownEntity]:
    """The class of an entity type that can be shared.

    Every type that can be is a crown entity, and none is a leaf support entity,
    which ``shareable.test.py`` checks.
    """
    if entity_type not in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
        raise InputValidationError(
            f"Entity type {entity_type} does not support shared access"
        )
    return cast(type[CrownEntity], concept_registry.get_entity_by_name(entity_type))


REFRESH_ACCESS_FOR_ENTITY_SERVICES: Final[
    Mapping[str, RefreshAccessForEntityService]
] = {
    NamedEntityTag.DOC.value: RefreshDocAccessService(),
    NamedEntityTag.DIR.value: RefreshDirAccessService(),
}


async def refresh_domain_specific_access_for_entity(
    ctx: DomainContext,
    uow: DomainUnitOfWork,
    entity_type: str,
    entity_ref_id: EntityId,
) -> None:
    """Run a registered domain-specific access refresh, if any, for the type."""
    service = REFRESH_ACCESS_FOR_ENTITY_SERVICES.get(entity_type)
    if service is None:
        return
    await service.refresh_for_entity(ctx, uow, entity_ref_id)

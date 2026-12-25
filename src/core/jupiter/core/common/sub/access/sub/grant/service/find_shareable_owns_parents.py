"""Find shareable entities that own a child via OwnsLink/ContainsLink filters."""

import dataclasses
from typing import Final, cast

from jupiter.core.common.sub.access.shareable import (
    ALLOWED_SHARED_ACCESS_OWNER_TYPES,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.entity import (
    ContainsLink,
    CrownEntity,
    IsRefId,
    OwnsLink,
    ParentLink,
)
from jupiter.framework.entity import (
    EntityLink as EntityLinkDesc,
)


class FindShareableOwnsParentsService:
    """Resolve shareable OwnsLink/ContainsLink parents for a crown child.

    Metric entries and smart list items ParentLink directly to their share
    root, so :class:`ReplicateParentRightsForEntityService` finds them via the
    parent walk. Schedule events instead hang off ``ScheduleDomain`` and are
    owned by a stream through ``OwnsMany(..., schedule_stream_ref_id=IsRefId())``.
    This service recovers those logical parents from the link descriptors so
    inheritance stays generic.
    """

    _concept_registry: Final[ConceptRegistry]

    def __init__(self, concept_registry: ConceptRegistry) -> None:
        """Constructor."""
        self._concept_registry = concept_registry

    def find_for_entity(self, entity: CrownEntity) -> list[EntityLink]:
        """Return shareable owners that point at ``entity`` via owns/contains links.

        Each of their links names one kind of child, by one filter.
        """
        child_type = entity.__class__
        parents: list[EntityLink] = []

        for type_name in ALLOWED_SHARED_ACCESS_OWNER_TYPES:
            # Every shareable type is a crown entity, which shareable.test.py checks.
            owner_cls = cast(
                type[CrownEntity], self._concept_registry.get_entity_by_name(type_name)
            )
            for field in owner_cls.__dict__.values():
                if not isinstance(field, (ContainsLink, OwnsLink)):
                    continue
                if field.the_type is not child_type:
                    continue

                owner_ref_id = self._owner_ref_id_from_child(entity, field)
                if owner_ref_id is None:
                    continue
                parents.append(EntityLink.std(type_name, owner_ref_id))

        return parents

    def _owner_ref_id_from_child(
        self,
        child: CrownEntity,
        link: EntityLinkDesc[CrownEntity],
    ) -> EntityId | None:
        """Invert an owns/contains filter that identifies the owner by ref id.

        Filters on the child's ``ParentLink`` (metric entry, smart list item, …)
        are skipped, as those inherit through the normal parent walk.
        """
        for filter_name, filter_rule in link.filters.items():
            if isinstance(
                filter_rule, IsRefId
            ) and not self._filter_targets_parent_link(child, filter_name):
                return cast(EntityId, getattr(child, filter_name))
        return None

    def _filter_targets_parent_link(
        self,
        child: CrownEntity,
        filter_name: str,
    ) -> bool:
        """Whether ``filter_name`` is the synthetic ``{parent_field}_ref_id``."""
        parent_field_name = filter_name.removesuffix("_ref_id")
        return any(
            field.name == parent_field_name and field.type is ParentLink
            for field in dataclasses.fields(child.__class__)
        )

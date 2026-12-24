"""Retrieve the history of mutations for a particular entity."""

from typing import cast

from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
    JupiterLoggedInReadonlyUseCase,
    is_real_user_ref_id,
    user_ref_id_from_mutation_context_str,
)
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.concepts.registry import ConceptNotFoundError
from jupiter.framework.entity import CrownEntity, LeafSupportEntity
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
    use_case_result_part,
)
from jupiter.framework.utils.generic_support_entity_explorer import (
    generic_support_entity_explorer,
)


@use_case_args
class GetEntityMutationHistoryArgs(UseCaseArgsBase):
    """Arguments for the entity mutation history."""

    entity_type: NamedEntityTag
    entity_ref_id: EntityId


@use_case_result_part
class HistoryEntry(UseCaseResultBase):
    """An instance of the history."""

    # Which mutation
    mutation_id: MutationId
    # Which entity
    entity_name: str
    # What
    mutation_name: str
    event_kind: str
    event_name: str
    # When
    timestamp: Timestamp
    # Who
    source: str
    user_ref_id: EntityId
    # Data
    entity_version: int
    data: str


@use_case_result
class GetEntityMutationHistoryResult(UseCaseResultBase):
    """Results for the entity mutation history."""

    entries: list[HistoryEntry]
    users: list[User]


@readonly_use_case()
class GetEntityMutationHistoryUseCase(
    JupiterLoggedInReadonlyUseCase[
        GetEntityMutationHistoryArgs, GetEntityMutationHistoryResult
    ]
):
    """Use case for loading the history of mutations for an entity."""

    async def _execute(
        self,
        context: JupiterLoggedInReadonlyContext,
        args: GetEntityMutationHistoryArgs,
    ) -> GetEntityMutationHistoryResult:
        """Execute the command's action."""
        linked_support_entities: list[tuple[str, EntityId]] = []
        try:
            entity_cls = self._concept_registry.get_entity_by_name(
                args.entity_type.value,
            )
        except ConceptNotFoundError:
            return GetEntityMutationHistoryResult(entries=[], users=[])

        # Only the history of what the user can see: a crown entity through its
        # access, the working memory of their workspace, and nothing else.
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            if issubclass(entity_cls, CrownEntity):
                crown_entity_reader = AclCrownEntityReader(uow, context.user.ref_id)
                try:
                    if issubclass(entity_cls, LeafSupportEntity):
                        # A support entity has no access of its own: it is
                        # read through the entity it supports.
                        root_entity = await uow.get_for(
                            cast(type[CrownEntity], entity_cls)
                        ).load_by_id(args.entity_ref_id, allow_archived=True)
                        await crown_entity_reader.load_entity(
                            cast(
                                type[CrownEntity],
                                self._concept_registry.get_entity_by_name(
                                    entity_cls.parent_type_name()
                                ),
                            ),
                            root_entity.parent_ref_id,
                            allow_archived=True,
                        )
                    else:
                        root_entity = await crown_entity_reader.load_entity(
                            cast(type[CrownEntity], entity_cls),
                            args.entity_ref_id,
                            allow_archived=True,
                        )
                except EntityNotFoundError:
                    return GetEntityMutationHistoryResult(entries=[], users=[])
                linked_support_entities = await generic_support_entity_explorer(
                    uow, root_entity
                )
            else:
                # Every other kind that is named is the working memory.
                assert entity_cls is WorkingMem
                working_mem_collection = await uow.get_for(
                    WorkingMemCollection
                ).load_by_parent(context.workspace.ref_id)
                working_mem = await uow.get_for(WorkingMem).load_by_parent(
                    working_mem_collection.ref_id
                )
                if working_mem.ref_id != args.entity_ref_id:
                    return GetEntityMutationHistoryResult(entries=[], users=[])

        all_events = (
            await self._invocation_reader.find_all_entity_events_by_timestamp_desc(
                args.entity_type.value,
                args.entity_ref_id,
            )
        )

        for linked_type_name, linked_ref_id in linked_support_entities:
            all_events.extend(
                await self._invocation_reader.find_all_entity_events_by_timestamp_desc(
                    linked_type_name,
                    linked_ref_id,
                )
            )

        all_events.sort(key=lambda e: e.timestamp, reverse=True)

        all_mutations: list[MutationInvocationRecord] = (
            await self._invocation_reader.find_all_invocation_records(
                list({m.mutation_id for m in all_events})
            )
        )
        all_mutations_by_ref_id = {m.mutation_id: m for m in all_mutations}

        user_ref_ids = {
            user_ref_id_from_mutation_context_str(e.context_str) for e in all_events
        }

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            all_users = await uow.get_for(User).find_all(
                allow_archived=True,
                filter_ref_ids=[
                    user_ref_id
                    for user_ref_id in user_ref_ids
                    if is_real_user_ref_id(user_ref_id)
                ],
            )

        return GetEntityMutationHistoryResult(
            entries=[
                HistoryEntry(
                    mutation_id=e.mutation_id,
                    entity_name=e.entity_type,
                    mutation_name=(
                        all_mutations_by_ref_id[e.mutation_id].name
                        if e.mutation_id in all_mutations_by_ref_id
                        else "Unknown"
                    ),
                    event_kind=e.kind.value,
                    event_name=e.name,
                    timestamp=e.timestamp,
                    source=e.source,
                    user_ref_id=user_ref_id_from_mutation_context_str(e.context_str),
                    entity_version=e.entity_version,
                    data=e.data,
                )
                for e in all_events
            ],
            users=all_users,
        )

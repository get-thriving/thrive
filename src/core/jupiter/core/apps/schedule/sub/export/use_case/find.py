"""Usecase for finding schedule exports."""

from collections import defaultdict

from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.tags.sub.link.service.load_tags_of import load_tags_of
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.config import (
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.crown_entity_support import (
    JupiterFindCrownEntityArgs,
    JupiterFindCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import (
    readonly_use_case,
)
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
    use_case_result_part,
)


@use_case_args
class ScheduleExportFindArgs(JupiterFindCrownEntityArgs):
    """Args."""

    include_notes: bool | None
    include_tags: bool | None
    allow_archived: bool | None
    filter_ref_ids: list[EntityId] | None


@use_case_result_part
class ScheduleExportFindResultEntry(UseCaseResultBase):
    """A single entry in the find schedule exports response."""

    schedule_export: ScheduleExport
    tags: list[Tag]
    note: Note | None


@use_case_result
class ScheduleExportFindResult(UseCaseResultBase):
    """The result."""

    entries: list[ScheduleExportFindResultEntry]


@readonly_use_case(WorkspaceFeature.SCHEDULE)
class ScheduleExportFindUseCase(
    JupiterFindCrownEntityUseCase[ScheduleExportFindArgs, ScheduleExportFindResult]
):
    """Usecase for finding schedule exports."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: ScheduleExportFindArgs,
    ) -> ScheduleExportFindResult:
        """Perform the transactional read."""
        include_notes = args.include_notes or False
        include_tags = args.include_tags or False
        allow_archived = args.allow_archived or False
        schedule_exports = await self.find_all_entities(
            uow,
            context.user.ref_id,
            ScheduleExport,
            allow_archived=allow_archived,
            filter_ref_ids=args.filter_ref_ids,
        )

        notes_by_schedule_export_ref_id: defaultdict[EntityId, Note] = defaultdict(None)
        if include_notes:
            notes = await uow.get_for(Note).find_all_generic(
                allow_archived=True,
                owner=[
                    EntityLink.std(NamedEntityTag.SCHEDULE_EXPORT.value, rid)
                    for rid in [se.ref_id for se in schedule_exports]
                ],
            )
            for n in notes:
                notes_by_schedule_export_ref_id[n.owner.ref_id] = n

        tag_links_by_schedule_export_ref_id, all_tags_by_ref_id = (
            await load_tags_of(
                uow,
                [
                    EntityLink.std(NamedEntityTag.SCHEDULE_EXPORT.value, se.ref_id)
                    for se in schedule_exports
                ],
            )
            if include_tags
            else ({}, {})
        )

        return ScheduleExportFindResult(
            entries=[
                ScheduleExportFindResultEntry(
                    schedule_export=se,
                    tags=(
                        [
                            all_tags_by_ref_id[rid]
                            for rid in tag_links_by_schedule_export_ref_id[
                                se.ref_id
                            ].ref_ids
                            if rid in all_tags_by_ref_id
                        ]
                        if se.ref_id in tag_links_by_schedule_export_ref_id
                        else []
                    ),
                    note=notes_by_schedule_export_ref_id.get(se.ref_id, None),
                )
                for se in schedule_exports
            ]
        )

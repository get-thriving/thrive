"""The use case for loading an initiative."""

from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.progress import (
    InitiativeProgressService,
)
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.common.sub.access.sub.grant.service.load_user_that_owns_entity import (
    LoadUserThatOwnsEntityService,
)
from jupiter.core.common.sub.access.sub.status.root import (
    AccessStatus,
    AccessStatusRepository,
)
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.locations.sub.link.root import LocationLinkRepository
from jupiter.core.common.sub.locations.sub.link.service.load import (
    LoadLocationForLinkService,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.tags.sub.link.root import TagLinkRepository
from jupiter.core.common.sub.tags.sub.tag.root import Tag
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterLoadCrownEntityArgs,
    JupiterLoadCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.user_light import UserLight
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitiativeLoadArgs(JupiterLoadCrownEntityArgs):
    """Initiative load args."""

    ref_id: EntityId
    allow_archived: bool | None


@use_case_result
class InitiativeLoadResult(UseCaseResultBase):
    """Initiative load result."""

    initiative: Initiative
    measures: list[InitiativeMeasureEntry]
    aspect: Aspect
    chapter: Chapter | None
    goal: Goal | None
    tags: list[Tag]
    contacts: list[Contact]
    location: Location | None
    note: Note | None
    owner: UserLight
    access_status: AccessStatus | None


@readonly_use_case(WorkspaceFeature.INITIATIVES)
class InitiativeLoadUseCase(
    JupiterLoadCrownEntityUseCase[InitiativeLoadArgs, InitiativeLoadResult]
):
    """The use case for loading an initiative with what hangs off it."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: InitiativeLoadArgs,
    ) -> InitiativeLoadResult:
        """Execute the command's action."""
        allow_archived = args.allow_archived or False
        initiative = await self.load_entity(
            uow, context.user.ref_id, Initiative, args.ref_id, allow_archived
        )
        owner_link = EntityLink.std(NamedEntityTag.INITIATIVE.value, initiative.ref_id)

        measures = await InitiativeProgressService().do_it(
            uow,
            context.user,
            self._time_provider.get_current_time(),
            [initiative],
            await uow.get_for(InitiativeMeasure).find_all_generic(
                parent_ref_id=initiative.ref_id, allow_archived=allow_archived
            ),
        )

        # Who can read the initiative can read where it is in the life plan.
        aspect = await uow.get_for(Aspect).load_by_id(initiative.aspect_ref_id)
        chapter = (
            await uow.get_for(Chapter).load_by_id(initiative.chapter_ref_id)
            if initiative.chapter_ref_id is not None
            else None
        )
        goal = (
            await uow.get_for(Goal).load_by_id(initiative.goal_ref_id)
            if initiative.goal_ref_id is not None
            else None
        )

        tag_link = await uow.get(TagLinkRepository).load_optional_for_owner(
            owner=owner_link
        )
        tags = (
            await uow.get_for(Tag).find_all_generic(
                allow_archived=False, ref_id=tag_link.ref_ids
            )
            if tag_link is not None
            else []
        )
        contact_link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            owner_link
        )
        contacts = (
            await uow.get_for(Contact).find_all_generic(
                allow_archived=False, ref_id=contact_link.contacts_ref_ids
            )
            if contact_link is not None
            else []
        )
        location = await LoadLocationForLinkService().do_it(
            uow,
            await uow.get(LocationLinkRepository).load_optional_for_owner(owner_link),
        )
        note = await uow.get(NoteRepository).load_optional_for_owner(
            owner_link, allow_archived=allow_archived
        )

        return InitiativeLoadResult(
            initiative=initiative,
            measures=measures[initiative.ref_id],
            aspect=aspect,
            chapter=chapter,
            goal=goal,
            tags=tags,
            contacts=contacts,
            location=location,
            note=note,
            owner=await LoadUserThatOwnsEntityService().do_it(uow, owner_link),
            access_status=await uow.get(
                AccessStatusRepository
            ).load_optional_for_entity_and_user(owner_link, context.user.ref_id),
        )

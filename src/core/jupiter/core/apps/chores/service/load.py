"""Shared service for loading a chore and its dependent entities."""

from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.common.sub.access.sub.grant.service.get_access_level_for_entity import (
    GetAccessLevelForEntityService,
)
from jupiter.core.common.sub.access.sub.grant.service.load_user_that_owns_entity import (
    LoadUserThatOwnsEntityService,
)
from jupiter.core.common.sub.access.sub.status.root import AccessStatus
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.inbox_tasks.root import (
    InboxTask,
    InboxTaskRepository,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.locations.sub.link.root import LocationLinkRepository
from jupiter.core.common.sub.locations.sub.link.service.load import (
    LoadLocationForLinkService,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.notes.root import Note, NoteRepository
from jupiter.core.common.sub.publish.sub.entity.root import (
    PublishEntity,
    PublishEntityRepository,
)
from jupiter.core.common.sub.tags.sub.link.root import TagLinkRepository
from jupiter.core.common.sub.tags.sub.tag.root import Tag, TagRepository
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.user_light import UserLight
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case_io import UseCaseResultBase, use_case_result


@use_case_result
class ChoreLoadResult(UseCaseResultBase):
    """ChoreLoadResult."""

    chore: Chore
    stack: ChoreStack | None
    aspect: Aspect
    chapter: Chapter | None
    goal: Goal | None
    inbox_tasks: list[InboxTask]
    inbox_tasks_total_cnt: int
    inbox_tasks_page_size: int
    tags: list[Tag]
    contacts: list[Contact]
    location: Location | None
    note: Note | None
    time_event_blocks: list[TimeEventInDayBlock]
    publish_entity: PublishEntity | None
    owner: UserLight
    access_status: AccessStatus | None


class ChoreLoadService:
    """Shared service for loading a chore and its dependent entities."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        workspace_ref_id: EntityId,
        chore: Chore,
        *,
        user_ref_id: EntityId | None = None,
        allow_archived: bool = False,
        inbox_task_retrieve_offset: int = 0,
        only_active_inbox_tasks: bool = False,
        include_publish_entity: bool = True,
    ) -> ChoreLoadResult:
        """Load a chore and its dependent entities.

        Callers must have already authorized access to the chore (via ACL or
        publish). Life-plan crown entities referenced on the chore are loaded
        below without a separate ACL check.
        """
        chore = await uow.get_for(Chore).load_by_id(
            chore.ref_id, allow_archived=allow_archived
        )
        # Aspect/chapter/goal are crown entities, but readable because the
        # caller already proved access to the chore that references them.
        aspect = await uow.get_for(Aspect).load_by_id(chore.aspect_ref_id)
        chapter = (
            await uow.get_for(Chapter).load_by_id(chore.chapter_ref_id)
            if chore.chapter_ref_id
            else None
        )
        goal = (
            await uow.get_for(Goal).load_by_id(chore.goal_ref_id)
            if chore.goal_ref_id
            else None
        )
        stack = (
            await uow.get_for(ChoreStack).load_by_id(
                chore.stack_ref_id, allow_archived=allow_archived
            )
            if chore.stack_ref_id
            else None
        )
        owner_link = EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
        if only_active_inbox_tasks:
            # For callers that show what's still to do, like the time plan's
            # activity panel: every active task, and no paging.
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(
                allow_archived=False,
                owner=owner_link,
                filter_status=InboxTaskStatus.all_workable_statuses(),
            )
            inbox_tasks_total_cnt = len(inbox_tasks)
        else:
            inbox_tasks_total_cnt = await uow.get(
                InboxTaskRepository
            ).count_all_for_owner(
                # The page below takes archived tasks too, so they count.
                allow_archived=True,
                owner=owner_link,
            )
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(
                allow_archived=True,
                owner=owner_link,
                retrieve_offset=inbox_task_retrieve_offset,
                retrieve_limit=InboxTaskRepository.PAGE_SIZE,
            )

        note = await uow.get(NoteRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
            allow_archived=allow_archived,
        )

        tag_link = await uow.get(TagLinkRepository).load_optional_for_owner(
            owner=EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
        )
        if tag_link is not None:
            tags = await uow.get(TagRepository).find_all_generic(
                allow_archived=False,
                ref_id=tag_link.ref_ids,
            )
        else:
            tags = []
        contact_link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
        )
        if contact_link is not None:
            contacts = await uow.get_for(Contact).find_all_generic(
                allow_archived=False,
                ref_id=contact_link.contacts_ref_ids,
            )
        else:
            contacts = []

        location_link = await uow.get(LocationLinkRepository).load_optional_for_owner(
            EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
        )
        location = await LoadLocationForLinkService().do_it(uow, location_link)

        time_event_blocks = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id),
        )

        owner_link = EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
        publish_entity = None
        if include_publish_entity:
            publish_entity = await uow.get(
                PublishEntityRepository
            ).load_optional_for_owner(
                owner_link,
                allow_archived=allow_archived,
            )

        owner = await LoadUserThatOwnsEntityService().do_it(uow, owner_link)
        access_status = (
            await GetAccessLevelForEntityService().do_it(uow, owner_link, user_ref_id)
            if user_ref_id is not None
            else None
        )

        return ChoreLoadResult(
            chore=chore,
            stack=stack,
            aspect=aspect,
            chapter=chapter,
            goal=goal,
            inbox_tasks=inbox_tasks,
            inbox_tasks_total_cnt=inbox_tasks_total_cnt,
            inbox_tasks_page_size=InboxTaskRepository.PAGE_SIZE,
            tags=tags,
            contacts=contacts,
            location=location,
            note=note,
            time_event_blocks=time_event_blocks,
            publish_entity=publish_entity,
            owner=owner,
            access_status=access_status,
        )

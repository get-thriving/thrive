"""Shared service for loading a big plan and its dependent entities."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.stats import BigPlanStats, BigPlanStatsRepository
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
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
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case_io import UseCaseResultBase, use_case_result


@use_case_result
class BigPlanLoadResult(UseCaseResultBase):
    """BigPlanLoadResult."""

    big_plan: BigPlan
    aspect: Aspect
    chapter: Chapter | None
    goal: Goal | None
    milestones: list[BigPlanMilestone]
    inbox_tasks: list[InboxTask]
    inbox_tasks_total_cnt: int
    inbox_tasks_page_size: int
    tags: list[Tag]
    contacts: list[Contact]
    location: Location | None
    note: Note | None
    time_event_blocks: list[TimeEventInDayBlock]
    stats: BigPlanStats
    publish_entity: PublishEntity | None
    owner: UserLight
    access_status: AccessStatus | None


class BigPlanLoadService:
    """Shared service for loading a big plan and its dependent entities."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        workspace_ref_id: EntityId,
        big_plan: BigPlan,
        *,
        user_ref_id: EntityId | None = None,
        allow_archived: bool = False,
        inbox_task_retrieve_offset: int = 0,
        paginate_inbox_tasks: bool = False,
        only_active_inbox_tasks: bool = False,
        inbox_tasks_completed_after: Timestamp | None = None,
        include_publish_entity: bool = True,
    ) -> BigPlanLoadResult:
        """Load a big plan and its dependent entities.

        Callers must have already authorized access to the big plan (via ACL or
        publish). Life-plan crown entities referenced on the big plan, and
        milestones owned by it, are loaded below without a separate ACL check.
        """
        big_plan = await uow.get_for(BigPlan).load_by_id(
            big_plan.ref_id, allow_archived=allow_archived
        )
        # Aspect/chapter/goal are crown entities, but readable because the
        # caller already proved access to the big plan that references them.
        aspect = await uow.get_for(Aspect).load_by_id(big_plan.aspect_ref_id)
        chapter = (
            await uow.get_for(Chapter).load_by_id(big_plan.chapter_ref_id)
            if big_plan.chapter_ref_id
            else None
        )
        goal = (
            await uow.get_for(Goal).load_by_id(big_plan.goal_ref_id)
            if big_plan.goal_ref_id
            else None
        )
        # Milestones are accessed as children of the already-authorized big plan.
        milestones = await uow.get_for(BigPlanMilestone).find_all_generic(
            parent_ref_id=big_plan.ref_id,
            allow_archived=False,
        )
        owner_link = EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id)

        if only_active_inbox_tasks:
            # For callers that show what's still to do, like the time plan's
            # activity panel: everything active, plus what was finished
            # recently, with no paging.
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(
                allow_archived=False,
                owner=owner_link,
                filter_status=InboxTaskStatus.all_workable_statuses(),
            )
            if inbox_tasks_completed_after is not None:
                recently_done = await uow.get(
                    InboxTaskRepository
                ).find_all_for_owner_created_desc(
                    allow_archived=True,
                    owner=owner_link,
                    filter_completed_after=inbox_tasks_completed_after,
                )
                seen = {it.ref_id for it in inbox_tasks}
                inbox_tasks = inbox_tasks + [
                    it for it in recently_done if it.ref_id not in seen
                ]
                inbox_tasks.sort(key=lambda it: it.created_time.the_ts, reverse=True)
            inbox_tasks_total_cnt = len(inbox_tasks)
            inbox_tasks_page_size = max(inbox_tasks_total_cnt, 1)
        elif paginate_inbox_tasks:
            inbox_tasks_total_cnt = await uow.get(
                InboxTaskRepository
            ).count_all_for_owner(
                # The pages below take in archived tasks too, so the count has to.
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
            inbox_tasks_page_size = InboxTaskRepository.PAGE_SIZE
        else:
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(
                allow_archived=allow_archived,
                owner=owner_link,
            )
            inbox_tasks_total_cnt = len(inbox_tasks)
            inbox_tasks_page_size = max(inbox_tasks_total_cnt, 1)

        tag_link = await uow.get(TagLinkRepository).load_optional_for_owner(
            owner=owner_link,
        )
        if tag_link is not None:
            tags = await uow.get(TagRepository).find_all_generic(
                allow_archived=False,
                ref_id=tag_link.ref_ids,
            )
        else:
            tags = []
        contact_link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            owner_link,
        )
        if contact_link is not None:
            contacts = await uow.get_for(Contact).find_all_generic(
                allow_archived=False,
                ref_id=contact_link.contacts_ref_ids,
            )
        else:
            contacts = []

        location_link = await uow.get(LocationLinkRepository).load_optional_for_owner(
            owner_link,
        )
        location = await LoadLocationForLinkService().do_it(uow, location_link)

        note = await uow.get(NoteRepository).load_optional_for_owner(
            owner_link,
            allow_archived=allow_archived,
        )
        time_event_blocks = await uow.get_for(TimeEventInDayBlock).find_all_generic(
            allow_archived=False,
            owner=owner_link,
        )
        stats = await uow.get(BigPlanStatsRepository).load_by_key_optional(
            big_plan.ref_id
        )
        if stats is None:
            raise Exception("Stats not found")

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
            await uow.get(AccessStatusRepository).load_optional_for_entity_and_user(
                owner_link, user_ref_id
            )
            if user_ref_id is not None
            else None
        )

        return BigPlanLoadResult(
            big_plan=big_plan,
            aspect=aspect,
            chapter=chapter,
            goal=goal,
            milestones=milestones,
            inbox_tasks=inbox_tasks,
            inbox_tasks_total_cnt=inbox_tasks_total_cnt,
            inbox_tasks_page_size=inbox_tasks_page_size,
            tags=tags,
            contacts=contacts,
            location=location,
            note=note,
            time_event_blocks=time_event_blocks,
            stats=stats,
            publish_entity=publish_entity,
            owner=owner,
            access_status=access_status,
        )

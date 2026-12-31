"""A big plan."""

import abc
from typing import Iterable

from jupiter.core.apps.big_plans.name import BigPlanName
from jupiter.core.apps.big_plans.stats import BigPlanStats
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.sub.milestones.root import BigPlanMilestone
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsEntityLinkStd,
    IsRefId,
    LeafEntity,
    OwnsAtMostOne,
    OwnsMany,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.record import ContainsOneRecord
from jupiter.framework.storage.repository import LeafEntityRepository
from jupiter.framework.update_action import UpdateAction


@entity("BigPlanCollection")
class BigPlan(LeafEntity):
    """A big plan."""

    big_plan_collection: ParentLink
    aspect_ref_id: EntityId
    chapter_ref_id: EntityId | None
    goal_ref_id: EntityId | None
    name: BigPlanName
    status: BigPlanStatus
    is_key: bool
    eisen: Eisen
    difficulty: Difficulty
    actionable_date: ADate | None
    due_date: ADate | None
    scheduling_params: SchedulingParams
    working_time: Timestamp | None
    completed_time: Timestamp | None
    dependency_ref_ids: list[EntityId]

    milestones = ContainsMany(BigPlanMilestone, big_plan_ref_id=IsRefId())
    inbox_tasks = OwnsMany(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value),
    )
    time_event_in_day_blocks = OwnsMany(
        TimeEventInDayBlock,
        owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value),
    )
    tag_link = OwnsAtMostOne(
        TagLink, owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value)
    )
    location_link = OwnsAtMostOne(
        LocationLink, owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value)
    )
    contact_link = OwnsAtMostOne(
        ContactLink, owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value)
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value))
    publish_entity = OwnsAtMostOne(
        PublishEntity, owner=IsEntityLinkStd(NamedEntityTag.BIG_PLAN.value)
    )
    stats = ContainsOneRecord(BigPlanStats, big_plan_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_big_plan(
        ctx: DomainContext,
        big_plan_collection_ref_id: EntityId,
        aspect_ref_id: EntityId,
        chapter_ref_id: EntityId | None,
        goal_ref_id: EntityId | None,
        name: BigPlanName,
        status: BigPlanStatus,
        is_key: bool,
        eisen: Eisen,
        difficulty: Difficulty,
        actionable_date: ADate | None,
        due_date: ADate | None,
        scheduling_params: SchedulingParams,
        dependency_ref_ids: list[EntityId],
    ) -> "BigPlan":
        """Create a big plan."""
        BigPlan._check_actionable_and_due_dates(actionable_date, due_date)
        new_dependency_ref_ids = BigPlan._check_dependencies(dependency_ref_ids)
        working_time = ctx.action_timestamp if status.is_working_or_more else None
        completed_time = ctx.action_timestamp if status.is_completed else None

        return BigPlan._create(
            ctx,
            big_plan_collection=ParentLink(big_plan_collection_ref_id),
            aspect_ref_id=aspect_ref_id,
            chapter_ref_id=chapter_ref_id,
            goal_ref_id=goal_ref_id,
            name=name,
            status=status,
            is_key=is_key,
            eisen=eisen,
            difficulty=difficulty,
            actionable_date=actionable_date,
            due_date=due_date,
            scheduling_params=scheduling_params,
            working_time=working_time,
            completed_time=completed_time,
            dependency_ref_ids=new_dependency_ref_ids,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[BigPlanName],
        status: UpdateAction[BigPlanStatus],
        aspect_ref_id: UpdateAction[EntityId],
        chapter_ref_id: UpdateAction[EntityId | None],
        goal_ref_id: UpdateAction[EntityId | None],
        is_key: UpdateAction[bool],
        eisen: UpdateAction[Eisen],
        difficulty: UpdateAction[Difficulty],
        actionable_date: UpdateAction[ADate | None],
        due_date: UpdateAction[ADate | None],
        scheduling_params: UpdateAction[SchedulingParams],
        dependency_ref_ids: UpdateAction[list[EntityId]],
    ) -> "BigPlan":
        """Update the big plan."""
        BigPlan._check_actionable_and_due_dates(
            actionable_date.or_else(self.actionable_date),
            due_date.or_else(self.due_date),
        )
        new_dependency_ref_ids = BigPlan._check_dependencies(
            dependency_ref_ids.or_else(self.dependency_ref_ids),
            self.ref_id,
        )
        new_name = name.or_else(self.name)

        new_working_time = self.working_time
        new_completed_time = self.completed_time
        if status.should_change:
            if (
                not self.status.is_working_or_more
                and status.just_the_value.is_working_or_more
            ):
                new_working_time = ctx.action_timestamp
            elif (
                self.status.is_working_or_more
                and not status.just_the_value.is_working_or_more
            ):
                new_working_time = None

            if not self.status.is_completed and status.just_the_value.is_completed:
                new_completed_time = ctx.action_timestamp
            elif self.status.is_completed and not status.just_the_value.is_completed:
                new_completed_time = None
            new_status = status.just_the_value
        else:
            new_status = self.status

        new_actionable_date = actionable_date.or_else(self.actionable_date)
        new_due_date = due_date.or_else(self.due_date)
        new_eisen = eisen.or_else(self.eisen)
        new_difficulty = difficulty.or_else(self.difficulty)

        return self._new_version(
            ctx,
            name=new_name,
            status=new_status,
            aspect_ref_id=aspect_ref_id.or_else(self.aspect_ref_id),
            chapter_ref_id=chapter_ref_id.or_else(self.chapter_ref_id),
            goal_ref_id=goal_ref_id.or_else(self.goal_ref_id),
            is_key=is_key.or_else(self.is_key),
            eisen=new_eisen,
            difficulty=new_difficulty,
            working_time=new_working_time,
            completed_time=new_completed_time,
            actionable_date=new_actionable_date,
            due_date=new_due_date,
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
            dependency_ref_ids=new_dependency_ref_ids,
        )

    @update_entity_action
    def change_dates_via_time_plan(
        self,
        ctx: DomainContext,
        actionable_date: ADate,
        due_date: ADate,
    ) -> "BigPlan":
        """Update the inbox task."""
        self._check_actionable_and_due_dates(actionable_date, due_date)

        return self._new_version(
            ctx, actionable_date=actionable_date, due_date=due_date
        )

    @property
    def is_working(self) -> bool:
        """Whether this task is being worked on or not."""
        return self.status.is_working

    @property
    def is_working_or_more(self) -> bool:
        """Whether this task is being worked on or not."""
        return self.status.is_working_or_more

    @property
    def is_completed(self) -> bool:
        """Whether the big plan is completed or not."""
        return self.status.is_completed

    @staticmethod
    def _check_dependencies(
        dependency_ref_ids: list[EntityId],
        ref_id: EntityId | None = None,
    ) -> list[EntityId]:
        """Normalise the big plans this one depends on, dropping duplicates."""
        new_dependency_ref_ids: list[EntityId] = []
        for dependency_ref_id in dependency_ref_ids:
            if ref_id is not None and dependency_ref_id == ref_id:
                raise InputValidationError(
                    "A big plan cannot depend on itself",
                )
            if dependency_ref_id in new_dependency_ref_ids:
                continue
            new_dependency_ref_ids.append(dependency_ref_id)
        return new_dependency_ref_ids

    @staticmethod
    def _check_actionable_and_due_dates(
        actionable_date: ADate | None,
        due_date: ADate | None,
    ) -> None:
        if actionable_date is None or due_date is None:
            return

        if actionable_date > due_date:
            raise InputValidationError(
                f"The actionable date {actionable_date} should be before the due date {due_date}",
            )


class BigPlanRepository(LeafEntityRepository[BigPlan], abc.ABC):
    """A repository of big plans."""

    @abc.abstractmethod
    async def find_completed_in_range(
        self,
        parent_ref_id: EntityId,
        allow_archived: bool | JupiterArchivalReason | list[JupiterArchivalReason],
        filter_start_completed_date: ADate,
        filter_end_completed_date: ADate,
        filter_exclude_ref_ids: Iterable[EntityId] | None = None,
    ) -> list[BigPlan]:
        """Find all completed big plans in a time range."""

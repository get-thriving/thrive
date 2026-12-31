"""Shared service for loading a time plan and its dependent entities."""

from typing import cast

from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.big_plans.root import BigPlan, BigPlanRepository
from jupiter.core.apps.big_plans.stats import BigPlanStats, BigPlanStatsRepository
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.chores.sub.stack.root import ChoreStack
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.chapters.root import Chapter
from jupiter.core.apps.life_plan.sub.goals.root import Goal
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.life_plan_links import (
    TimePlanAspectLink,
    TimePlanChapterLink,
    TimePlanGoalLink,
)
from jupiter.core.apps.time_plans.root import TimePlan, TimePlanRepository
from jupiter.core.apps.time_plans.sub.activity.compute_doneness import (
    compute_activity_doneness,
)
from jupiter.core.apps.time_plans.sub.activity.doneness import TimePlanActivityDoneness
from jupiter.core.apps.time_plans.sub.activity.root import TimePlanActivity
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common import schedules
from jupiter.core.common.sub.access.sub.grant.service.get_access_level_for_entity import (
    GetAccessLevelForEntityService,
)
from jupiter.core.common.sub.access.sub.grant.service.load_user_that_owns_entity import (
    LoadUserThatOwnsEntityService,
)
from jupiter.core.common.sub.access.sub.status.root import AccessStatus
from jupiter.core.common.sub.inbox_tasks import parent_link_namespace
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import (
    PublishEntity,
    PublishEntityRepository,
)
from jupiter.core.common.sub.tags.sub.link.root import TagLinkRepository
from jupiter.core.common.sub.tags.sub.tag.root import Tag, TagRepository
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
    TimeEventInDayBlockRepository,
)
from jupiter.core.crown_entity_reader import CrownEntityReader
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.user_light import UserLight
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.gather_settled import gather_settled
from jupiter.framework.storage.repository import (
    DomainUnitOfWork,
    EntityNotFoundError,
)
from jupiter.framework.use_case_io import UseCaseResultBase, use_case_result


@use_case_result
class TimePlanLoadResult(UseCaseResultBase):
    """TimePlanLoadResult."""

    time_plan: TimePlan
    tags: list[Tag]
    note: Note
    activities: list[TimePlanActivity]
    activity_time_event_blocks: list[TimeEventInDayBlock]
    chapters: list[Chapter]
    aspects: list[Aspect]
    goals: list[Goal]
    target_inbox_tasks: list[InboxTask] | None
    target_big_plans: list[BigPlan] | None
    big_plan_stats: list[BigPlanStats] | None
    target_todo_tasks: list[TodoTask] | None
    target_habits: list[Habit] | None
    target_habit_stacks: list[HabitStack] | None
    target_chores: list[Chore] | None
    target_chore_stacks: list[ChoreStack] | None
    activity_doneness: dict[EntityId, TimePlanActivityDoneness] | None
    completed_nontarget_inbox_tasks: list[InboxTask] | None
    completed_nontarget_big_plans: list[BigPlan] | None
    sub_period_time_plans: list[TimePlan] | None
    higher_time_plan: TimePlan | None
    previous_time_plan: TimePlan | None
    publish_entity: PublishEntity | None
    owner: UserLight
    access_status: AccessStatus | None


class TimePlanLoadService:
    """Shared service for loading a time plan and its dependent entities."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        time_plan: TimePlan,
        *,
        crown_entity_reader: CrownEntityReader,
        user_ref_id: EntityId | None = None,
        allow_archived: bool = False,
        include_targets: bool = False,
        include_completed_nontarget: bool = False,
        include_other_time_plans: bool = False,
        include_publish_entity: bool = True,
    ) -> TimePlanLoadResult:
        """Load a time plan together with the entities that hang off it.

        Callers must have already authorized access to the time plan (via ACL or
        publish). Life-plan crown entities and activity targets linked to the
        time plan are loaded below without a separate ACL check — access to the
        plan implies the linked entities are loadable for rendering it.
        """
        time_plan = await crown_entity_reader.load_entity(
            TimePlan, time_plan.ref_id, allow_archived=allow_archived
        )
        # A time plan is shown as it is in its own workspace, whoever looks
        # at it: what it takes in comes from there, not from theirs.
        time_plan_domain = await uow.get_for(TimePlanDomain).load_by_id(
            time_plan.time_plan_domain.ref_id
        )
        workspace = await uow.get_for(Workspace).load_by_id(
            time_plan_domain.workspace.ref_id
        )
        time_plan_link = EntityLink.std(
            NamedEntityTag.TIME_PLAN.value, time_plan.ref_id
        )
        schedule = schedules.get_schedule(
            period=time_plan.period,
            name=time_plan.name,
            right_now=time_plan.right_now.to_timestamp_at_end_of_day(),
        )

        async def load_activities() -> list[TimePlanActivity]:
            # Activities hang off the time plan; do not ACL-filter them separately.
            return list(
                await uow.get_for(TimePlanActivity).find_all(
                    parent_ref_id=time_plan.ref_id,
                    allow_archived=False,
                )
            )

        async def load_note() -> Note:
            notes = await uow.get_for(Note).find_all_generic(
                parent_ref_id=None,
                allow_archived=allow_archived,
                owner=time_plan_link,
            )
            if not notes:
                raise EntityNotFoundError(
                    f"Could not find note for time plan {time_plan.ref_id}"
                )
            return notes[0]

        async def load_tags() -> list[Tag]:
            tag_link = await uow.get(TagLinkRepository).load_optional_for_owner(
                owner=time_plan_link,
            )
            if tag_link is None:
                return []
            return list(
                await uow.get(TagRepository).find_all_generic(
                    allow_archived=False,
                    ref_id=tag_link.ref_ids,
                )
            )

        async def load_chapters() -> list[Chapter]:
            if not workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN):
                return []
            chapter_links = await uow.get_for_record(TimePlanChapterLink).find_all(
                time_plan.ref_id
            )
            chapter_ref_ids = list({link.chapter_ref_id for link in chapter_links})
            if not chapter_ref_ids:
                return []
            return list(
                await uow.get_for(Chapter).find_all_generic(
                    allow_archived=True,
                    ref_id=chapter_ref_ids,
                )
            )

        async def load_aspects() -> list[Aspect]:
            if not workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN):
                return []
            aspect_links = await uow.get_for_record(TimePlanAspectLink).find_all(
                time_plan.ref_id
            )
            aspect_ref_ids = list({link.aspect_ref_id for link in aspect_links})
            if not aspect_ref_ids:
                return []
            return list(
                await uow.get_for(Aspect).find_all_generic(
                    allow_archived=True,
                    ref_id=aspect_ref_ids,
                )
            )

        async def load_goals() -> list[Goal]:
            if not workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN):
                return []
            goal_links = await uow.get_for_record(TimePlanGoalLink).find_all(
                time_plan.ref_id
            )
            goal_ref_ids = list({link.goal_ref_id for link in goal_links})
            if not goal_ref_ids:
                return []
            return list(
                await uow.get_for(Goal).find_all_generic(
                    allow_archived=True,
                    ref_id=goal_ref_ids,
                )
            )

        async def load_big_plan_collection() -> BigPlanCollection | None:
            if not workspace.is_feature_available(WorkspaceFeature.BIG_PLANS):
                return None
            return await uow.get_for(BigPlanCollection).load_by_parent(workspace.ref_id)

        async def load_sub_period_time_plans() -> list[TimePlan] | None:
            if not include_other_time_plans:
                return None
            return await crown_entity_reader.retain_accessible_entities(
                TimePlan,
                await uow.get(TimePlanRepository).find_all_in_range(
                    parent_ref_id=time_plan.time_plan_domain.ref_id,
                    allow_archived=False,
                    filter_periods=time_plan.period.all_smaller_periods,
                    filter_start_date=schedule.first_day,
                    filter_end_date=schedule.end_day,
                ),
                allow_archived=False,
            )

        async def load_higher_time_plan() -> TimePlan | None:
            if not include_other_time_plans:
                return None
            candidate = await uow.get(TimePlanRepository).find_higher(
                parent_ref_id=time_plan.time_plan_domain.ref_id,
                allow_archived=False,
                period=time_plan.period,
                right_now=time_plan.right_now,
            )
            if candidate is None:
                return None
            accessible = await crown_entity_reader.load_all_entities(
                TimePlan,
                [candidate.ref_id],
                allow_archived=False,
            )
            return accessible[0] if len(accessible) > 0 else None

        async def load_previous_time_plan() -> TimePlan | None:
            if not include_other_time_plans:
                return None
            candidate = await uow.get(TimePlanRepository).find_previous(
                parent_ref_id=time_plan.time_plan_domain.ref_id,
                allow_archived=False,
                period=time_plan.period,
                right_now=time_plan.right_now,
            )
            if candidate is None:
                return None
            accessible = await crown_entity_reader.load_all_entities(
                TimePlan,
                [candidate.ref_id],
                allow_archived=False,
            )
            return accessible[0] if len(accessible) > 0 else None

        async def load_publish_entity() -> PublishEntity | None:
            if not include_publish_entity:
                return None
            return await uow.get(PublishEntityRepository).load_optional_for_owner(
                time_plan_link,
                allow_archived=allow_archived,
            )

        async def load_access_status() -> AccessStatus | None:
            if user_ref_id is None:
                return None
            return await GetAccessLevelForEntityService().do_it(
                uow, time_plan_link, user_ref_id
            )

        # Independent of each other — keyed only by the time plan / workspace.
        (
            activities,
            note,
            tags,
            chapters,
            aspects,
            goals,
            inbox_task_collection,
            big_plan_collection,
            sub_period_time_plans,
            higher_time_plan,
            previous_time_plan,
            publish_entity,
            owner,
            access_status,
        ) = cast(
            tuple[
                list[TimePlanActivity],
                Note,
                list[Tag],
                list[Chapter],
                list[Aspect],
                list[Goal],
                InboxTaskCollection,
                BigPlanCollection | None,
                list[TimePlan] | None,
                TimePlan | None,
                TimePlan | None,
                PublishEntity | None,
                UserLight,
                AccessStatus | None,
            ],
            await gather_settled(
                load_activities(),
                load_note(),
                load_tags(),
                load_chapters(),
                load_aspects(),
                load_goals(),
                uow.get_for(InboxTaskCollection).load_by_parent(workspace.ref_id),
                load_big_plan_collection(),
                load_sub_period_time_plans(),
                load_higher_time_plan(),
                load_previous_time_plan(),
                load_publish_entity(),
                LoadUserThatOwnsEntityService().do_it(uow, time_plan_link),
                load_access_status(),
            ),
        )

        async def load_activity_time_event_blocks() -> list[TimeEventInDayBlock]:
            if not activities or not workspace.is_feature_available(
                WorkspaceFeature.SCHEDULE
            ):
                return []
            return await uow.get(TimeEventInDayBlockRepository).find_for_owner(
                owner=[
                    EntityLink.std(
                        NamedEntityTag.TIME_PLAN_ACTIVITY.value, activity.ref_id
                    )
                    for activity in activities
                ],
                allow_archived=False,
            )

        async def load_target_inbox_tasks() -> list[InboxTask] | None:
            if not include_targets:
                return None
            target_inbox_task_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_inbox_task}
            )
            return list(
                await uow.get_for(InboxTask).find_all_generic(
                    allow_archived=True,
                    ref_id=target_inbox_task_ref_ids,
                )
            )

        async def load_target_todo_tasks() -> list[TodoTask] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.TODO_TASK
            ):
                return None
            target_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_todo_task}
            )
            if len(target_ref_ids) == 0:
                return []
            return list(
                await uow.get_for(TodoTask).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=target_ref_ids,
                )
            )

        async def load_target_habits() -> list[Habit] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.HABITS
            ):
                return None
            target_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_habit}
            )
            if len(target_ref_ids) == 0:
                return []
            return list(
                await uow.get_for(Habit).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=target_ref_ids,
                )
            )

        async def load_target_habit_stacks() -> list[HabitStack] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.HABITS
            ):
                return None
            target_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_habit_stack}
            )
            if len(target_ref_ids) == 0:
                return []
            return list(
                await uow.get_for(HabitStack).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=target_ref_ids,
                )
            )

        async def load_target_chores() -> list[Chore] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.CHORES
            ):
                return None
            target_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_chore}
            )
            if len(target_ref_ids) == 0:
                return []
            return list(
                await uow.get_for(Chore).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=target_ref_ids,
                )
            )

        async def load_target_chore_stacks() -> list[ChoreStack] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.CHORES
            ):
                return None
            target_ref_ids = list(
                {a.target.ref_id for a in activities if a.is_target_chore_stack}
            )
            if len(target_ref_ids) == 0:
                return []
            return list(
                await uow.get_for(ChoreStack).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=target_ref_ids,
                )
            )

        # Don't load every historical inbox task for habit/chore owners —
        # only tasks that are themselves activities belong in the result.
        (
            activity_time_event_blocks,
            target_inbox_tasks,
            target_todo_tasks,
            target_habits,
            target_habit_stacks,
            target_chores,
            target_chore_stacks,
        ) = cast(
            tuple[
                list[TimeEventInDayBlock],
                list[InboxTask] | None,
                list[TodoTask] | None,
                list[Habit] | None,
                list[HabitStack] | None,
                list[Chore] | None,
                list[ChoreStack] | None,
            ],
            await gather_settled(
                load_activity_time_event_blocks(),
                load_target_inbox_tasks(),
                load_target_todo_tasks(),
                load_target_habits(),
                load_target_habit_stacks(),
                load_target_chores(),
                load_target_chore_stacks(),
            ),
        )

        async def load_todo_owned_inbox_tasks() -> list[InboxTask]:
            if not target_todo_tasks:
                return []
            return list(
                await uow.get_for(InboxTask).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    owner=[
                        EntityLink.std(NamedEntityTag.TODO_TASK.value, todo.ref_id)
                        for todo in target_todo_tasks
                    ],
                )
            )

        async def load_target_big_plans() -> list[BigPlan] | None:
            if not include_targets or not workspace.is_feature_available(
                WorkspaceFeature.BIG_PLANS
            ):
                return None
            target_big_plan_ref_ids = {
                a.target.ref_id for a in activities if a.is_target_big_plan
            }
            # Also load parent big plans of target inbox tasks — the UI
            # inherits feasability from those parents. They are loaded with
            # the targets.
            assert target_inbox_tasks is not None
            target_big_plan_ref_ids.update(
                it.owner.ref_id
                for it in target_inbox_tasks
                if it.owner.the_type == NamedEntityTag.BIG_PLAN.value
            )
            return list(
                await uow.get_for(BigPlan).find_all_generic(
                    parent_ref_id=None,
                    allow_archived=True,
                    ref_id=list(target_big_plan_ref_ids),
                )
            )

        todo_owned_inbox_tasks, target_big_plans = cast(
            tuple[list[InboxTask], list[BigPlan] | None],
            await gather_settled(
                load_todo_owned_inbox_tasks(),
                load_target_big_plans(),
            ),
        )
        if target_inbox_tasks is not None and todo_owned_inbox_tasks:
            merged_target_inbox_tasks = list(target_inbox_tasks)
            seen_inbox_task_ref_ids = {it.ref_id for it in merged_target_inbox_tasks}
            for inbox_task in todo_owned_inbox_tasks:
                if inbox_task.ref_id in seen_inbox_task_ref_ids:
                    continue
                seen_inbox_task_ref_ids.add(inbox_task.ref_id)
                merged_target_inbox_tasks.append(inbox_task)
            target_inbox_tasks = merged_target_inbox_tasks

        async def load_completed_nontarget_inbox_tasks() -> list[InboxTask] | None:
            if not include_completed_nontarget or target_inbox_tasks is None:
                return None
            completed = await uow.get(InboxTaskRepository).find_completed_in_range(
                parent_ref_id=inbox_task_collection.ref_id,
                allow_archived=True,
                filter_start_completed_date=schedule.first_day,
                filter_end_completed_date=schedule.end_day,
                filter_include_parent_link_namespaces=[
                    parent_link_namespace.TODO_TASK,
                    parent_link_namespace.BIG_PLAN,
                ],
                filter_exclude_ref_ids=[it.ref_id for it in target_inbox_tasks],
            )
            # These are not in the plan, so having the plan says nothing of
            # them: an inbox task is seen by whoever can see what it is for.
            accessible_owners: set[tuple[str, EntityId]] = set()
            owner_types: list[tuple[type[TodoTask | BigPlan], str]] = [
                (TodoTask, NamedEntityTag.TODO_TASK.value),
                (BigPlan, NamedEntityTag.BIG_PLAN.value),
            ]
            for owner_type, owner_tag in owner_types:
                accessible_owners.update(
                    (owner_tag, ref_id)
                    for ref_id in await crown_entity_reader.check_all_entities(
                        owner_type,
                        list(
                            {
                                task.owner.ref_id
                                for task in completed
                                if task.owner.the_type == owner_tag
                            }
                        ),
                        allow_archived=True,
                    )
                )
            return [
                task
                for task in completed
                if (task.owner.the_type, task.owner.ref_id) in accessible_owners
            ]

        async def load_completed_nontarget_big_plans() -> list[BigPlan] | None:
            if (
                not include_completed_nontarget
                or target_big_plans is None
                or big_plan_collection is None
            ):
                return None
            return await crown_entity_reader.retain_accessible_entities(
                BigPlan,
                await uow.get(BigPlanRepository).find_completed_in_range(
                    parent_ref_id=big_plan_collection.ref_id,
                    allow_archived=True,
                    filter_start_completed_date=schedule.first_day,
                    filter_end_completed_date=schedule.end_day,
                    filter_exclude_ref_ids=[bp.ref_id for bp in target_big_plans],
                ),
                allow_archived=True,
            )

        (
            completed_nontarget_inbox_tasks,
            completed_nontarget_big_plans,
        ) = cast(
            tuple[list[InboxTask] | None, list[BigPlan] | None],
            await gather_settled(
                load_completed_nontarget_inbox_tasks(),
                load_completed_nontarget_big_plans(),
            ),
        )

        big_plan_stats = None
        if include_targets and workspace.is_feature_available(
            WorkspaceFeature.BIG_PLANS
        ):
            stats_ref_ids = [bp.ref_id for bp in target_big_plans or []]
            if completed_nontarget_big_plans:
                stats_ref_ids.extend(bp.ref_id for bp in completed_nontarget_big_plans)
            if stats_ref_ids:
                big_plan_stats = await uow.get(BigPlanStatsRepository).find_all(
                    stats_ref_ids
                )
            else:
                big_plan_stats = []

        activity_doneness = None
        if include_targets:
            activity_doneness = compute_activity_doneness(
                time_plan,
                activities,
                target_inbox_tasks or [],
                target_big_plans,
                target_habits,
                target_habit_stacks,
                target_chores,
                target_chore_stacks,
            )

        return TimePlanLoadResult(
            time_plan=time_plan,
            tags=tags,
            note=note,
            activities=list(activities),
            activity_time_event_blocks=activity_time_event_blocks,
            chapters=chapters,
            aspects=aspects,
            goals=goals,
            target_inbox_tasks=target_inbox_tasks,
            target_big_plans=target_big_plans,
            big_plan_stats=big_plan_stats,
            target_todo_tasks=target_todo_tasks,
            target_habits=target_habits,
            target_habit_stacks=target_habit_stacks,
            target_chores=target_chores,
            target_chore_stacks=target_chore_stacks,
            activity_doneness=activity_doneness,
            completed_nontarget_inbox_tasks=completed_nontarget_inbox_tasks,
            completed_nontarget_big_plans=completed_nontarget_big_plans,
            sub_period_time_plans=sub_period_time_plans,
            higher_time_plan=higher_time_plan,
            previous_time_plan=previous_time_plan,
            publish_entity=publish_entity,
            owner=owner,
            access_status=access_status,
        )

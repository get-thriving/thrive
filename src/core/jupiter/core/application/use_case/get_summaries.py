"""A use case for retrieving summaries about entities."""

from typing import Final

from jupiter.core.application.fast_info_repository import (
    AspectSummary,
    BigPlanSummary,
    ChapterSummary,
    ChoreSummary,
    DirSummary,
    FastInfoRepository,
    GoalSummary,
    HabitSummary,
    InitiativeSummary,
    JournalSummary,
    MetricSummary,
    MilestoneSummary,
    PersonSummary,
    ScheduleStreamSummary,
    SmartListSummary,
    TodoTaskSummary,
    VacationSummary,
)
from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.sub.dir.root import DirRepository
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect, AspectRepository
from jupiter.core.apps.life_plan.sub.visions.root import Vision
from jupiter.core.apps.life_plan.sub.visions.status import VisionStatus
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.common.sub.access.shareable import ALLOWED_SHARED_ACCESS_OWNER_TYPES
from jupiter.core.common.sub.access.sub.invite.root import AccessInvite
from jupiter.core.common.sub.access.sub.request.root import AccessRequest
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterFindCrownEntityArgs,
    JupiterFindCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)

# Cascade-only types are not useful collaboration entry points.
_COLLABORATION_ENTITY_TYPES: Final[frozenset[str]] = frozenset(
    ALLOWED_SHARED_ACCESS_OWNER_TYPES
    - {
        NamedEntityTag.TIME_PLAN_ACTIVITY.value,
        NamedEntityTag.SMART_LIST_ITEM.value,
        NamedEntityTag.METRIC_ENTRY.value,
    }
)


@use_case_args
class GetSummariesArgs(JupiterFindCrownEntityArgs):
    """Get summaries args."""

    allow_archived: bool | None
    include_user: bool | None
    include_workspace: bool | None
    include_life_plan: bool | None
    include_active_visions: bool | None
    include_schedule_streams: bool | None
    include_vacations: bool | None
    include_aspects: bool | None
    include_chapters: bool | None
    include_goals: bool | None
    include_milestones: bool | None
    include_todo_tasks: bool | None
    include_journals_last_year: bool | None
    include_habits: bool | None
    include_chores: bool | None
    include_big_plans: bool | None
    include_initiatives: bool | None
    include_smart_lists: bool | None
    include_metrics: bool | None
    include_persons: bool | None


@use_case_result
class GetSummariesResult(UseCaseResultBase):
    """Get summaries result."""

    user: User | None
    workspace: Workspace | None
    life_plan: LifePlan | None
    active_vision: Vision | None
    vacations: list[VacationSummary] | None
    schedule_streams: list[ScheduleStreamSummary] | None
    root_aspect: AspectSummary | None
    root_dir: DirSummary | None
    aspects: list[AspectSummary] | None
    chapters: list[ChapterSummary] | None
    goals: list[GoalSummary] | None
    milestones: list[MilestoneSummary] | None
    todo_tasks: list[TodoTaskSummary] | None
    journals_last_year: list[JournalSummary] | None
    habits: list[HabitSummary] | None
    chores: list[ChoreSummary] | None
    big_plans: list[BigPlanSummary] | None
    initiatives: list[InitiativeSummary] | None
    smart_lists: list[SmartListSummary] | None
    metrics: list[MetricSummary] | None
    persons: list[PersonSummary] | None
    # Unacknowledged invites and open requests addressed to the current user.
    access_invites: list[AccessInvite]
    access_requests: list[AccessRequest]


@readonly_use_case()
class GetSummariesUseCase(
    JupiterFindCrownEntityUseCase[GetSummariesArgs, GetSummariesResult]
):
    """The use case for retrieving summaries about entities."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: GetSummariesArgs,
    ) -> GetSummariesResult:
        """Execute the command."""
        user = context.user
        workspace = context.workspace
        allow_archived = args.allow_archived is True
        user_ref_id = context.user.ref_id
        fast_info = uow.get(FastInfoRepository)

        vacation_collection = await uow.get_for(VacationCollection).load_by_parent(
            workspace.ref_id,
        )
        todo_domain = await uow.get_for(TodoDomain).load_by_parent(
            workspace.ref_id,
        )
        schedule_domain = await uow.get_for(ScheduleDomain).load_by_parent(
            workspace.ref_id
        )
        life_plan = await uow.get_for(LifePlan).load_by_parent(
            workspace.ref_id,
        )
        habit_collection = await uow.get_for(HabitCollection).load_by_parent(
            workspace.ref_id,
        )
        chore_collection = await uow.get_for(ChoreCollection).load_by_parent(
            workspace.ref_id,
        )
        journal_collection = await uow.get_for(JournalCollection).load_by_parent(
            workspace.ref_id,
        )
        big_plan_collection = await uow.get_for(BigPlanCollection).load_by_parent(
            workspace.ref_id,
        )
        initiative_collection = await uow.get_for(InitiativeCollection).load_by_parent(
            workspace.ref_id,
        )
        smart_list_collection = await uow.get_for(SmartListCollection).load_by_parent(
            workspace.ref_id,
        )
        metric_collection = await uow.get_for(MetricCollection).load_by_parent(
            workspace.ref_id,
        )
        prm = await uow.get_for(PRM).load_by_parent(
            workspace.ref_id,
        )

        doc_collection = await uow.get_for(DocCollection).load_by_parent(
            workspace.ref_id,
        )
        root_dir_real = await uow.get(DirRepository).load_root_dir(
            doc_collection.ref_id,
        )
        root_dir = DirSummary(
            ref_id=root_dir_real.ref_id,
            parent_dir_ref_id=root_dir_real.parent_dir_ref_id,
            name=root_dir_real.name,
        )

        vacations = None
        if (
            workspace.is_feature_available(WorkspaceFeature.VACATIONS)
            and args.include_vacations
        ):
            vacations = await fast_info.find_all_vacation_summaries(
                parent_ref_id=vacation_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        active_vision = None
        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and args.include_active_visions
        ):
            active_visions = await uow.get_for(Vision).find_all_generic(
                parent_ref_id=life_plan.ref_id,
                allow_archived=False,
                status=VisionStatus.ACTIVE,
            )
            if len(active_visions) > 0:
                active_vision = active_visions[0]

        schedule_streams = None
        if (
            workspace.is_feature_available(WorkspaceFeature.SCHEDULE)
            and args.include_schedule_streams
        ):
            schedule_streams = await fast_info.find_all_schedule_stream_summaries(
                parent_ref_id=schedule_domain.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        root_aspect_real = await uow.get(AspectRepository).load_root_aspect(
            life_plan.ref_id
        )
        await self.check_entity(uow, user_ref_id, Aspect, root_aspect_real.ref_id)
        root_aspect = AspectSummary(
            ref_id=root_aspect_real.ref_id,
            parent_aspect_ref_id=root_aspect_real.parent_aspect_ref_id,
            name=root_aspect_real.name,
            order_of_child_aspects=root_aspect_real.order_of_child_aspects,
        )
        aspects = None
        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and args.include_aspects
        ):
            aspects = await fast_info.find_all_aspect_summaries(
                parent_ref_id=life_plan.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        todo_tasks = None
        if (
            workspace.is_feature_available(WorkspaceFeature.TODO_TASK)
            and args.include_todo_tasks
        ):
            todo_tasks = await fast_info.find_all_todo_task_summaries(
                parent_ref_id=todo_domain.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        chapters = None
        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and args.include_chapters
        ):
            chapters = await fast_info.find_all_chapter_summaries(
                parent_ref_id=life_plan.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        milestones = None
        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and args.include_milestones
        ):
            milestones = await fast_info.find_all_milestone_summaries(
                parent_ref_id=life_plan.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        goals = None
        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and args.include_goals
        ):
            goals = await fast_info.find_all_goal_summaries(
                parent_ref_id=life_plan.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        journals_last_year = None
        if (
            workspace.is_feature_available(WorkspaceFeature.JOURNALS)
            and args.include_journals_last_year
        ):
            journals_last_year = await fast_info.find_all_journal_summaries(
                parent_ref_id=journal_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
                filter_start_date=self._time_provider.get_current_date().subtract_days(
                    400
                ),
                filter_end_date=self._time_provider.get_current_date().add_days(30),
            )

        habits = None
        if (
            workspace.is_feature_available(WorkspaceFeature.HABITS)
            and args.include_habits
        ):
            habits = await fast_info.find_all_habit_summaries(
                parent_ref_id=habit_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        chores = None
        if (
            workspace.is_feature_available(WorkspaceFeature.CHORES)
            and args.include_chores
        ):
            chores = await fast_info.find_all_chore_summaries(
                parent_ref_id=chore_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        big_plans = None
        if (
            workspace.is_feature_available(WorkspaceFeature.BIG_PLANS)
            and args.include_big_plans
        ):
            big_plans = await fast_info.find_all_big_plan_summaries(
                parent_ref_id=big_plan_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        initiatives = None
        if (
            workspace.is_feature_available(WorkspaceFeature.INITIATIVES)
            and args.include_initiatives
        ):
            initiatives = await fast_info.find_all_initiative_summaries(
                parent_ref_id=initiative_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        smart_lists = None
        if (
            workspace.is_feature_available(WorkspaceFeature.SMART_LISTS)
            and args.include_smart_lists
        ):
            smart_lists = await fast_info.find_all_smart_list_summaries(
                parent_ref_id=smart_list_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        metrics = None
        if (
            workspace.is_feature_available(WorkspaceFeature.METRICS)
            and args.include_metrics
        ):
            metrics = await fast_info.find_all_metric_summaries(
                parent_ref_id=metric_collection.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )
        persons = None
        if (
            workspace.is_feature_available(WorkspaceFeature.PRM)
            and args.include_persons
        ):
            persons = await fast_info.find_all_person_summaries(
                parent_ref_id=prm.ref_id,
                user_ref_id=user_ref_id,
                allow_archived=allow_archived,
            )

        access_invites = await fast_info.find_all_access_invites_for_user(
            user_ref_id=user_ref_id,
            filter_entity_types=_COLLABORATION_ENTITY_TYPES,
        )
        access_requests = await fast_info.find_all_incoming_access_requests(
            user_ref_id=user_ref_id,
            filter_entity_types=_COLLABORATION_ENTITY_TYPES,
        )

        return GetSummariesResult(
            user=user if args.include_user else None,
            workspace=workspace if args.include_workspace else None,
            life_plan=life_plan if args.include_life_plan else None,
            active_vision=active_vision,
            schedule_streams=schedule_streams,
            vacations=vacations,
            root_aspect=root_aspect,
            root_dir=root_dir,
            aspects=aspects,
            chapters=chapters,
            goals=goals,
            milestones=milestones,
            todo_tasks=todo_tasks,
            journals_last_year=journals_last_year,
            habits=habits,
            chores=chores,
            big_plans=big_plans,
            initiatives=initiatives,
            smart_lists=smart_lists,
            metrics=metrics,
            persons=persons,
            access_invites=access_invites,
            access_requests=access_requests,
        )

"""Use case for creating a workspace and linking it to an existing user."""

from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.docs.root import DocCollection
from jupiter.core.apps.docs.sub.dir.name import DirName
from jupiter.core.apps.docs.sub.dir.root import Dir
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.name import AspectName
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.life_plan.sub.milestones.name import MilestoneName
from jupiter.core.apps.life_plan.sub.milestones.root import Milestone
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.schedule.sub.external_sync_log.root import (
    ScheduleExternalSyncLog,
)
from jupiter.core.apps.schedule.sub.stream.color import ScheduleStreamColor
from jupiter.core.apps.schedule.sub.stream.name import ScheduleStreamName
from jupiter.core.apps.schedule.sub.stream.root import ScheduleStream
from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.generation_approach import TimePlanGenerationApproach
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.auth.sub.local.sub.recovery_token.plain import RecoveryTokenPlain
from jupiter.core.auth.sub.local.sub.recovery_token.root import RecoveryToken
from jupiter.core.common.birth_year import BirthYear
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.grant.service.grant_rights_to_user import (
    GrantRightsToUserService,
)
from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.root import WORKING_MEM_CLEANUP_TASK_DIFFICULTY
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.root import PublishDomain
from jupiter.core.common.sub.search.domain import SearchDomain
from jupiter.core.common.sub.search.mutation_log_record import SearchMutationLogRecord
from jupiter.core.common.sub.tags.root import TagDomain
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.timezone import Timezone
from jupiter.core.config import (
    JupiterGuestMutationContext,
    JupiterGuestMutationUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gc.log import GCLog
from jupiter.core.gen.log import GenLog
from jupiter.core.home.config import HomeConfig
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.group import PushIntegrationGroup
from jupiter.core.push_integrations.sub.email.task_collection import EmailTaskCollection
from jupiter.core.push_integrations.sub.slack.task_collection import SlackTaskCollection
from jupiter.core.stats.log import StatsLog
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLink,
    UserWorkspaceLinkNotFoundError,
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User
from jupiter.core.users.service.load_session_user import LoadSessionUserService
from jupiter.core.utils.feature_flag_controls import infer_feature_flag_controls
from jupiter.core.workspaces.name import WorkspaceName
from jupiter.core.workspaces.root import Workspace, WorkspaceAlreadyExistsError
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.secure import secure_class
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case_io import (
    UseCaseArgsBase,
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class InitCreateWorkspaceArgs(UseCaseArgsBase):
    """Init create workspace use case arguments.

    The workspace is for the user signed in, who has just signed up.
    """

    timezone: Timezone
    birthday: Birthday
    birth_year: BirthYear
    name: WorkspaceName
    first_schedule_stream_name: ScheduleStreamName
    root_aspect_name: AspectName
    feature_flags: set[WorkspaceFeature]


@use_case_result
class InitCreateWorkspaceResult(UseCaseResultBase):
    """Init create workspace use case result."""

    new_workspace: Workspace
    recovery_token: RecoveryTokenPlain | None


@secure_class
class InitCreateWorkspaceUseCase(
    JupiterGuestMutationUseCase[InitCreateWorkspaceArgs, InitCreateWorkspaceResult]
):
    """Use case for creating a workspace and linking it to an existing user."""

    async def _execute(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterGuestMutationContext,
        args: InitCreateWorkspaceArgs,
    ) -> InitCreateWorkspaceResult:
        """Execute the command's action."""
        _, workspace_feature_flags_controls = infer_feature_flag_controls(
            self._global_properties
        )

        workspace_feature_flags = {}
        for workspace_feature in WorkspaceFeature:
            workspace_feature_flags[workspace_feature] = (
                True
                if workspace_feature in args.feature_flags
                else workspace_feature_flags_controls.standard_flag_for(
                    workspace_feature
                )
            )

        new_recovery_token: RecoveryTokenPlain | None = None

        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            user = await LoadSessionUserService().do_it(uow, context)
            if not user.verified:
                raise InputValidationError(
                    "Verify your email address before creating a workspace"
                )
            user = user.update(
                context.domain_context,
                name=UpdateAction.do_nothing(),
                timezone=UpdateAction.change_to(args.timezone),
            )
            user = await uow.get_for(User).save(user)

            try:
                await uow.get(UserWorkspaceLinkRepository).load_by_user(user.ref_id)
            except UserWorkspaceLinkNotFoundError:
                pass
            else:
                raise WorkspaceAlreadyExistsError(
                    f"A workspace already exists for user with id {user.ref_id}"
                )

            new_workspace = Workspace.new_workspace(
                ctx=context.domain_context,
                name=args.name,
                feature_flag_controls=workspace_feature_flags_controls,
                feature_flags=workspace_feature_flags,
            )
            new_workspace = await uow.get_for(Workspace).create(new_workspace)

            new_home_config = HomeConfig.new_home_config(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_home_config = await uow.get_for(HomeConfig).create(new_home_config)

            new_vacation_collection = VacationCollection.new_vacation_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_vacation_collection = await uow.get_for(VacationCollection).create(
                new_vacation_collection,
            )

            new_life_plan = LifePlan.new_life_plan(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
                birthday=args.birthday,
                birth_year=args.birth_year,
            )
            new_life_plan = await uow.get_for(LifePlan).create(
                new_life_plan,
            )

            new_root_aspect = Aspect.new_root_aspect(
                ctx=context.domain_context,
                life_plan_ref_id=new_life_plan.ref_id,
                name=args.root_aspect_name,
            )
            new_root_aspect = await uow.get_for(Aspect).create(
                new_root_aspect,
            )
            await GrantRightsToUserService(self._concept_registry).do_it(
                context.domain_context,
                uow,
                EntityLink.std(Aspect.__name__, new_root_aspect.ref_id),
                user.ref_id,
                AccessLevel.OWNER,
            )

            new_birth_milestone = Milestone.new_milestone(
                ctx=context.domain_context,
                life_plan_ref_id=new_life_plan.ref_id,
                name=MilestoneName("Birth"),
                aspect_ref_id=new_root_aspect.ref_id,
                date=new_life_plan.birthday_date,
            )
            new_birth_milestone = await uow.get_for(Milestone).create(
                new_birth_milestone
            )
            await GrantRightsToUserService(self._concept_registry).do_it(
                context.domain_context,
                uow,
                EntityLink.std(Milestone.__name__, new_birth_milestone.ref_id),
                user.ref_id,
                AccessLevel.OWNER,
            )

            new_inbox_task_collection = InboxTaskCollection.new_inbox_task_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_inbox_task_collection = await uow.get_for(InboxTaskCollection).create(
                new_inbox_task_collection,
            )

            new_note_collection = NoteCollection.new_note_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_note_collection = await uow.get_for(NoteCollection).create(
                new_note_collection
            )

            new_working_mem_collection = (
                WorkingMemCollection.new_working_mem_collection(
                    ctx=context.domain_context,
                    workspace_ref_id=new_workspace.ref_id,
                    generation_period=RecurringTaskPeriod.DAILY,
                    cleanup_task_scheduling_params=SchedulingParams.default_for(
                        WORKING_MEM_CLEANUP_TASK_DIFFICULTY
                    ),
                )
            )
            new_working_mem_collection = await uow.get_for(WorkingMemCollection).create(
                new_working_mem_collection,
            )

            new_working_mem = WorkingMem.new_working_mem(
                ctx=context.domain_context,
                working_mem_collection_ref_id=new_working_mem_collection.ref_id,
            )
            new_working_mem = await uow.get_for(WorkingMem).create(new_working_mem)

            new_working_mem_note = Note.new_note(
                ctx=context.domain_context,
                note_collection_ref_id=new_note_collection.ref_id,
                owner=EntityLink.std(
                    NamedEntityTag.WORKING_MEM.value,
                    new_working_mem.ref_id,
                ),
                content=[],
            )
            await uow.get_for(Note).create(new_working_mem_note)

            new_time_plan_domain = TimePlanDomain.new_time_plan_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
                periods={RecurringTaskPeriod.QUARTERLY, RecurringTaskPeriod.WEEKLY},
                generation_approach=TimePlanGenerationApproach.BOTH_PLAN_AND_TASK,
                generation_in_advance_days={
                    RecurringTaskPeriod.QUARTERLY: 14,
                    RecurringTaskPeriod.WEEKLY: 3,
                },
                planning_task_eisen=Eisen.IMPORTANT,
                planning_task_difficulty=Difficulty.MEDIUM,
                planning_task_scheduling_params=SchedulingParams.default_for(
                    Difficulty.MEDIUM
                ),
                include_aspects_in_note=False,
                include_goals_in_note=False,
            )
            new_time_plan_domain = await uow.get_for(TimePlanDomain).create(
                new_time_plan_domain
            )

            new_todo_domain = TodoDomain.new_todo_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_todo_domain = await uow.get_for(TodoDomain).create(new_todo_domain)

            new_schedule_domain = ScheduleDomain.new_schedule_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_schedule_domain = await uow.get_for(ScheduleDomain).create(
                new_schedule_domain,
            )

            new_schedule_external_sync_log = (
                ScheduleExternalSyncLog.new_schedule_external_sync_log(
                    ctx=context.domain_context,
                    schedule_domain_ref_id=new_schedule_domain.ref_id,
                )
            )
            new_schedule_external_sync_log = await uow.get_for(
                ScheduleExternalSyncLog
            ).create(new_schedule_external_sync_log)

            new_first_schedule_stream = ScheduleStream.new_schedule_stream_for_user(
                ctx=context.domain_context,
                schedule_domain_ref_id=new_schedule_domain.ref_id,
                name=args.first_schedule_stream_name,
                color=ScheduleStreamColor.BLUE,
            )
            new_first_schedule_stream = await uow.get_for(ScheduleStream).create(
                new_first_schedule_stream,
            )
            await GrantRightsToUserService(self._concept_registry).do_it(
                context.domain_context,
                uow,
                EntityLink.std(
                    ScheduleStream.__name__, new_first_schedule_stream.ref_id
                ),
                user.ref_id,
                AccessLevel.OWNER,
            )

            new_habit_collection = HabitCollection.new_habit_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_habit_collection = await uow.get_for(HabitCollection).create(
                new_habit_collection,
            )

            new_chore_collection = ChoreCollection.new_chore_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_chore_collection = await uow.get_for(ChoreCollection).create(
                new_chore_collection,
            )

            new_big_plan_collection = BigPlanCollection.new_big_plan_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_big_plan_collection = await uow.get_for(BigPlanCollection).create(
                new_big_plan_collection,
            )

            new_initiative_collection = InitiativeCollection.new_initiative_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_initiative_collection = await uow.get_for(InitiativeCollection).create(
                new_initiative_collection,
            )

            journal_collection = JournalCollection.new_journal_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
                periods={RecurringTaskPeriod.WEEKLY},
                generation_approach=JournalGenerationApproach.BOTH_JOURNAL_AND_TASK,
                generation_in_advance_days={
                    RecurringTaskPeriod.WEEKLY: 3,
                },
                writing_task_eisen=Eisen.IMPORTANT,
                writing_task_difficulty=Difficulty.MEDIUM,
                writing_task_scheduling_params=SchedulingParams.default_for(
                    Difficulty.MEDIUM
                ),
                include_aspects_in_note=False,
                include_goals_in_note=False,
            )
            journal_collection = await uow.get_for(JournalCollection).create(
                journal_collection,
            )

            new_doc_collection = DocCollection.new_doc_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_doc_collection = await uow.get_for(DocCollection).create(
                new_doc_collection
            )

            new_root_doc_dir = Dir.new_root_dir(
                ctx=context.domain_context,
                doc_collection_ref_id=new_doc_collection.ref_id,
                name=DirName("Root"),
            )
            new_root_doc_dir = await uow.get_for(Dir).create(new_root_doc_dir)
            await GrantRightsToUserService(self._concept_registry).do_it(
                context.domain_context,
                uow,
                EntityLink.std(Dir.__name__, new_root_doc_dir.ref_id),
                user.ref_id,
                AccessLevel.OWNER,
            )

            new_smart_list_collection = SmartListCollection.new_smart_list_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_smart_list_collection = await uow.get_for(SmartListCollection).create(
                new_smart_list_collection,
            )

            new_metric_collection = MetricCollection.new_metric_collection(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_metric_collection = await uow.get_for(MetricCollection).create(
                new_metric_collection,
            )

            new_prm = PRM.new_prm(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_prm = await uow.get_for(PRM).create(
                new_prm,
            )

            # Seed some default circles inspired by the person relationship enum.
            default_circle_names = [
                "Family",
                "Friend",
                "Work Buddy",
                "School Buddy",
                "Colleague",
                "Acquaintance",
                "Other",
            ]
            for circle_name in default_circle_names:
                new_circle = Circle.new_circle(
                    ctx=context.domain_context,
                    prm_ref_id=new_prm.ref_id,
                    name=CircleName(circle_name),
                )
                new_circle = await uow.get_for(Circle).create(new_circle)
                await GrantRightsToUserService(self._concept_registry).do_it(
                    context.domain_context,
                    uow,
                    EntityLink.std(Circle.__name__, new_circle.ref_id),
                    user.ref_id,
                    AccessLevel.OWNER,
                )

            new_push_integration_group = (
                PushIntegrationGroup.new_push_integration_group(
                    ctx=context.domain_context,
                    workspace_ref_id=new_workspace.ref_id,
                )
            )
            new_push_integration_group = await uow.get_for(PushIntegrationGroup).create(
                new_push_integration_group,
            )

            new_slack_task_collection = SlackTaskCollection.new_slack_task_collection(
                ctx=context.domain_context,
                push_integration_group_ref_id=new_push_integration_group.ref_id,
            )
            new_slack_task_collection = await uow.get_for(SlackTaskCollection).create(
                new_slack_task_collection,
            )

            new_email_task_collection = EmailTaskCollection.new_email_task_collection(
                ctx=context.domain_context,
                push_integration_group_ref_id=new_push_integration_group.ref_id,
            )
            new_email_task_collection = await uow.get_for(EmailTaskCollection).create(
                new_email_task_collection,
            )

            new_time_event_domain = TimeEventDomain.new_time_event_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_time_event_domain = await uow.get_for(TimeEventDomain).create(
                new_time_event_domain
            )

            new_tag_domain = TagDomain.new_tag_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_tag_domain = await uow.get_for(TagDomain).create(new_tag_domain)

            new_contact_domain = ContactDomain.new_contact_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_contact_domain = await uow.get_for(ContactDomain).create(
                new_contact_domain
            )

            new_location_domain = LocationDomain.new_location_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_location_domain = await uow.get_for(LocationDomain).create(
                new_location_domain
            )

            new_gc_log = GCLog.new_gc_log(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_gc_log = await uow.get_for(GCLog).create(new_gc_log)

            new_gen_log = GenLog.new_gen_log(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_gen_log = await uow.get_for(GenLog).create(new_gen_log)

            new_stats_log = StatsLog.new_stats_log(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_stats_log = await uow.get_for(StatsLog).create(new_stats_log)

            new_search_domain = SearchDomain.new_search_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_search_domain = await uow.get_for(SearchDomain).create(
                new_search_domain
            )

            new_publish_domain = PublishDomain.new_publish_domain(
                ctx=context.domain_context,
                workspace_ref_id=new_workspace.ref_id,
            )
            new_publish_domain = await uow.get_for(PublishDomain).create(
                new_publish_domain
            )

            new_user_workspace_link = UserWorkspaceLink.new_user_workspace_link(
                ctx=context.domain_context,
                user_ref_id=user.ref_id,
                workspace_ref_id=new_workspace.ref_id,
            )
            await uow.get_for(UserWorkspaceLink).create(new_user_workspace_link)

            if user.auth_sign_up_method == UserAuthMethod.LOCAL:
                auth = await uow.get_for(AuthLocal).load_by_parent(user.ref_id)
                new_recovery_token_entity, new_recovery_token = (
                    RecoveryToken.new_recovery_token(
                        context.domain_context,
                        auth_ref_id=auth.ref_id,
                    )
                )
                await uow.get_for(RecoveryToken).create(new_recovery_token_entity)

        # What was made is indexed after the answer, by the drain of the search
        # mutation log, as for every other mutation: the transaction is over, so
        # what it finds is there.
        async with (
            self._ports.search_indexing_storage_engine.get_unit_of_work() as iuow
        ):
            await iuow.search_mutation_log_record_repository.append_unindexed(
                SearchMutationLogRecord.new_unindexed(
                    ctx=context.domain_context,
                    search_domain_ref_id=new_search_domain.ref_id,
                    mutation_id=context.mutation_id,
                ),
            )

        return InitCreateWorkspaceResult(
            new_workspace=new_workspace,
            recovery_token=new_recovery_token,
        )

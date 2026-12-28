"""Generate tasks for a workspace."""

import typing
from collections import defaultdict
from typing import Final, Sequence, cast

from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.repeats_strategy import HabitRepeatsStrategy
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.habit.service.streak_recorder import (
    HabitStreakRecorderService,
)
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.journals.root import Journal
from jupiter.core.apps.journals.service.build_note import (
    BuildNoteService as BuildJournalNoteService,
)
from jupiter.core.apps.journals.source import JournalSource
from jupiter.core.apps.journals.stats import (
    JournalStats,
    JournalStatsRepository,
)
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.service.build_note import (
    BuildNoteService as BuildTimePlanNoteService,
)
from jupiter.core.apps.time_plans.source import TimePlanSource
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.vacations.sub.vacation.root import Vacation
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common import schedules
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.contacts.root import ContactDomain
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.parent_link_namespace import (
    LIFE_PLAN_EVAL,
    WORKING_MEM_CLEANUP,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.time_events.domain import TimeEventDomain
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
)
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.crown_entity_writer import AclCrownEntityWriter
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.log import GenLog
from jupiter.core.gen.log_entry import GenLogEntry
from jupiter.core.infer_sync_targets import infer_sync_targets_for_enabled_features
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.group import PushIntegrationGroup
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.task_collection import EmailTaskCollection
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.task_collection import SlackTaskCollection
from jupiter.core.sync_target import SyncTarget
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.concepts.registry import ConceptRegistry
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import NoFilter
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainStorageEngine
from jupiter.framework.use_case import UnavailableForContextError


class GenService:
    """Shared service for performing garbage collection."""

    _domain_storage_engine: Final[DomainStorageEngine]
    _concept_registry: Final[ConceptRegistry]

    def __init__(
        self,
        domain_storage_engine: DomainStorageEngine,
        concept_registry: ConceptRegistry,
    ) -> None:
        """Constructor."""
        self._domain_storage_engine = domain_storage_engine
        self._concept_registry = concept_registry

    async def do_it(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        workspace: Workspace,
        gen_even_if_not_modified: bool,
        today: ADate,
        gen_targets: list[SyncTarget],
        period: list[RecurringTaskPeriod] | None,
        filter_aspect_ref_ids: list[EntityId] | None = None,
        filter_habit_ref_ids: list[EntityId] | None = None,
        filter_chore_ref_ids: list[EntityId] | None = None,
        filter_metric_ref_ids: list[EntityId] | None = None,
        filter_person_ref_ids: list[EntityId] | None = None,
        filter_slack_task_ref_ids: list[EntityId] | None = None,
        filter_email_task_ref_ids: list[EntityId] | None = None,
    ) -> None:
        """Execute the service's action."""
        big_diff = list(
            set(gen_targets).difference(
                infer_sync_targets_for_enabled_features(user, workspace, gen_targets)
            )
        )
        if len(big_diff) > 0:
            raise UnavailableForContextError(
                f"Gen targets {','.join(s.value for s in big_diff)} are not supported in this workspace"
            )

        if (
            not workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and filter_aspect_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.LIFE_PLAN)
        if (
            not workspace.is_feature_available(WorkspaceFeature.HABITS)
            and filter_habit_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.HABITS)
        if (
            not workspace.is_feature_available(WorkspaceFeature.CHORES)
            and filter_chore_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.CHORES)
        if (
            not workspace.is_feature_available(WorkspaceFeature.METRICS)
            and filter_metric_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.METRICS)
        if (
            not workspace.is_feature_available(WorkspaceFeature.PRM)
            and filter_person_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.PRM)
        if (
            not workspace.is_feature_available(WorkspaceFeature.SLACK_TASKS)
            and filter_slack_task_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.SLACK_TASKS)
        if (
            not workspace.is_feature_available(WorkspaceFeature.EMAIL_TASKS)
            and filter_email_task_ref_ids is not None
        ):
            raise UnavailableForContextError(WorkspaceFeature.EMAIL_TASKS)

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            gen_log = await uow.get_for(GenLog).load_by_parent(workspace.ref_id)
            gen_log_entry = GenLogEntry.new_log_entry(
                ctx,
                gen_log_ref_id=gen_log.ref_id,
                gen_even_if_not_modified=gen_even_if_not_modified,
                today=today,
                gen_targets=gen_targets,
                period=period,
                filter_aspect_ref_ids=filter_aspect_ref_ids,
                filter_habit_ref_ids=filter_habit_ref_ids,
                filter_chore_ref_ids=filter_chore_ref_ids,
                filter_metric_ref_ids=filter_metric_ref_ids,
                filter_person_ref_ids=filter_person_ref_ids,
                filter_slack_task_ref_ids=filter_slack_task_ref_ids,
                filter_email_task_ref_ids=filter_email_task_ref_ids,
            )
            gen_log_entry = await uow.get_for(GenLogEntry).create(gen_log_entry)

            vacation_collection = await uow.get_for(VacationCollection).load_by_parent(
                workspace.ref_id,
            )
            all_vacations = await uow.get_for(Vacation).find_all(
                parent_ref_id=vacation_collection.ref_id,
            )
            life_plan = await uow.get_for(LifePlan).load_by_parent(
                workspace.ref_id,
            )
            all_syncable_aspects = await uow.get_for(Aspect).find_all_generic(
                parent_ref_id=life_plan.ref_id,
                allow_archived=False,
                ref_id=(
                    filter_aspect_ref_ids
                    if filter_aspect_ref_ids is not None
                    else NoFilter()
                ),
            )
            # The live aspects asked for, all of them when none were. It is only
            # empty when those asked for are gone, and then nothing is generated
            # for them, rather than for every aspect.
            filter_aspect_ref_ids = [p.ref_id for p in all_syncable_aspects]

            inbox_task_collection = await uow.get_for(
                InboxTaskCollection
            ).load_by_parent(
                workspace.ref_id,
            )
            journal_collection = await uow.get_for(JournalCollection).load_by_parent(
                workspace.ref_id,
            )
            working_mem_collection = await uow.get_for(
                WorkingMemCollection
            ).load_by_parent(
                workspace.ref_id,
            )
            time_plan_domain = await uow.get_for(TimePlanDomain).load_by_parent(
                workspace.ref_id,
            )
            habit_collection = await uow.get_for(HabitCollection).load_by_parent(
                workspace.ref_id,
            )
            chore_collection = await uow.get_for(ChoreCollection).load_by_parent(
                workspace.ref_id,
            )
            note_collection = await uow.get_for(NoteCollection).load_by_parent(
                workspace.ref_id,
            )
            time_event_domain = await uow.get_for(TimeEventDomain).load_by_parent(
                workspace.ref_id,
            )

        if (
            workspace.is_feature_available(WorkspaceFeature.WORKING_MEM)
            and SyncTarget.WORKING_MEM in gen_targets
        ):
            async with progress_reporter.section(
                "Generating working mem cleanup tasks"
            ):
                schedule = schedules.get_schedule(
                    working_mem_collection.generation_period,
                    EntityName("Cleanup WorkingMem.txt"),
                    today.to_timestamp_at_end_of_day(),
                    None,
                    None,
                    None,
                    None,
                    None,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_cleanup_inbox_tasks = await uow.get(
                        InboxTaskRepository
                    ).find_all_for_parent_link_namespaces(
                        parent_ref_id=inbox_task_collection.ref_id,
                        parent_link_namespaces=[WORKING_MEM_CLEANUP],
                        allow_archived=True,
                    )

                all_inbox_tasks_by_timeline = {}
                for inbox_task in all_cleanup_inbox_tasks:
                    all_inbox_tasks_by_timeline[_timeline_of(inbox_task)] = inbox_task

                found_inbox_task = all_inbox_tasks_by_timeline.get(
                    schedule.timeline, None
                )

                if found_inbox_task:
                    if (
                        not gen_even_if_not_modified
                        and found_inbox_task.last_modified_time
                        >= working_mem_collection.last_modified_time
                    ):
                        pass
                    else:
                        found_inbox_task = (
                            found_inbox_task.update_link_to_working_mem_cleanup(
                                ctx,
                                name=schedule.full_name,
                                recurring_timeline=schedule.timeline,
                                due_date=schedule.due_date,
                            )
                        )

                        async with self._domain_storage_engine.get_unit_of_work() as uow:
                            await uow.get_for(InboxTask).save(found_inbox_task)
                        gen_log_entry = gen_log_entry.add_entity_updated(
                            ctx,
                            found_inbox_task,
                        )
                else:
                    inbox_task = InboxTask.new_inbox_task_for_working_mem_cleanup(
                        ctx,
                        inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                        name=schedule.full_name,
                        due_date=schedule.due_date,
                        working_mem_collection_ref_id=working_mem_collection.ref_id,
                        recurring_task_timeline=schedule.timeline,
                        recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                    )

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        inbox_task = await uow.get_for(InboxTask).create(inbox_task)
                    gen_log_entry = gen_log_entry.add_entity_created(
                        ctx,
                        inbox_task,
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.TIME_PLANS)
            and SyncTarget.TIME_PLANS in gen_targets
        ):
            async with progress_reporter.section("Generating time plans"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    all_time_plans = await crown_entity_reader.find_all_entities(
                        TimePlan,
                        parent_ref_id=time_plan_domain.ref_id,
                        allow_archived=False,
                    )

                all_time_plans_by_timeline = {}
                for time_plan in all_time_plans:
                    all_time_plans_by_timeline[time_plan.timeline] = time_plan

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(
                                    NamedEntityTag.TIME_PLAN.value,
                                    tp.ref_id,
                                )
                                for tp in all_time_plans
                            ]
                            if all_time_plans
                            else []
                        ),
                    )

                all_inbox_tasks_by_timeline = {}
                for inbox_task in all_inbox_tasks:
                    all_inbox_tasks_by_timeline[_timeline_of(inbox_task)] = inbox_task

                gen_log_entry = await self._generate_time_plans_and_planning_tasks_for_time_plan_domain(
                    ctx,
                    progress_reporter=progress_reporter,
                    workspace=workspace,
                    user=user,
                    inbox_task_collection=inbox_task_collection,
                    note_collection=note_collection,
                    today=today,
                    period_filter=frozenset(period) if period else None,
                    time_plan_domain=time_plan_domain,
                    all_time_plans_by_timeline=all_time_plans_by_timeline,
                    all_inbox_tasks_by_timeline=all_inbox_tasks_by_timeline,
                    gen_even_if_not_modified=gen_even_if_not_modified,
                    gen_log_entry=gen_log_entry,
                )

        if (
            workspace.is_feature_available(WorkspaceFeature.HABITS)
            and SyncTarget.HABITS in gen_targets
        ):
            async with progress_reporter.section("Generating habits"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    all_habits = await crown_entity_reader.find_all_entities(
                        Habit,
                        parent_ref_id=habit_collection.ref_id,
                        allow_archived=False,
                        ref_id=filter_habit_ref_ids or NoFilter(),
                        aspect_ref_id=filter_aspect_ref_ids,
                    )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_collection_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.HABIT.value, rt.ref_id)
                                for rt in all_habits
                            ]
                            if all_habits
                            else []
                        ),
                    )

                all_inbox_tasks_by_habit_ref_id_and_timeline: dict[
                    tuple[EntityId, str],
                    list[InboxTask],
                ] = defaultdict(list)
                for inbox_task in all_collection_inbox_tasks:
                    all_inbox_tasks_by_habit_ref_id_and_timeline[
                        (inbox_task.owner.ref_id, _timeline_of(inbox_task))
                    ].append(inbox_task)

                for habit in all_habits:
                    gen_log_entry = await self._generate_inbox_tasks_for_habit(
                        ctx,
                        progress_reporter=progress_reporter,
                        user=user,
                        inbox_task_collection=inbox_task_collection,
                        today=today,
                        period_filter=frozenset(period) if period else None,
                        habit=habit,
                        all_inbox_tasks_by_habit_ref_id_and_timeline=all_inbox_tasks_by_habit_ref_id_and_timeline,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.CHORES)
            and SyncTarget.CHORES in gen_targets
        ):
            async with progress_reporter.section("Generating chores"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    all_chores = await crown_entity_reader.find_all_entities(
                        Chore,
                        parent_ref_id=chore_collection.ref_id,
                        allow_archived=False,
                        ref_id=filter_chore_ref_ids or NoFilter(),
                        aspect_ref_id=filter_aspect_ref_ids,
                    )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_collection_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.CHORE.value, rt.ref_id)
                                for rt in all_chores
                            ]
                            if all_chores
                            else []
                        ),
                    )

                all_inbox_tasks_by_chore_ref_id_and_timeline = {}
                for inbox_task in all_collection_inbox_tasks:
                    all_inbox_tasks_by_chore_ref_id_and_timeline[
                        (inbox_task.owner.ref_id, _timeline_of(inbox_task))
                    ] = inbox_task

                for chore in all_chores:
                    gen_log_entry = await self._generate_inbox_tasks_for_chore(
                        ctx,
                        progress_reporter=progress_reporter,
                        user=user,
                        workspace=workspace,
                        inbox_task_collection=inbox_task_collection,
                        today=today,
                        period_filter=frozenset(period) if period else None,
                        all_vacations=all_vacations,
                        chore=chore,
                        all_inbox_tasks_by_chore_ref_id_and_timeline=all_inbox_tasks_by_chore_ref_id_and_timeline,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.JOURNALS)
            and SyncTarget.JOURNALS in gen_targets
        ):
            async with progress_reporter.section("Generating journals"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    all_journals = await crown_entity_reader.find_all_entities(
                        Journal,
                        parent_ref_id=journal_collection.ref_id,
                        allow_archived=False,
                    )

                all_journals_by_timeline = {}
                for journal in all_journals:
                    all_journals_by_timeline[journal.timeline] = journal

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.JOURNAL.value, j.ref_id)
                                for j in all_journals
                            ]
                            if all_journals
                            else []
                        ),
                    )

                all_writing_tasks_by_timeline = {}
                for inbox_task in all_inbox_tasks:
                    all_writing_tasks_by_timeline[_timeline_of(inbox_task)] = inbox_task

                gen_log_entry = await self._generate_journals_and_writing_tasks_for_journal_collection(
                    ctx,
                    progress_reporter=progress_reporter,
                    workspace=workspace,
                    user=user,
                    inbox_task_collection=inbox_task_collection,
                    note_collection=note_collection,
                    today=today,
                    period_filter=frozenset(period) if period else None,
                    journal_collection=journal_collection,
                    all_journals_by_timeline=all_journals_by_timeline,
                    all_writing_tasks_by_timeline=all_writing_tasks_by_timeline,
                    gen_even_if_not_modified=gen_even_if_not_modified,
                    gen_log_entry=gen_log_entry,
                )

        if (
            workspace.is_feature_available(WorkspaceFeature.METRICS)
            and SyncTarget.METRICS in gen_targets
        ):
            async with progress_reporter.section("Generating for metrics"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    metric_collection = await uow.get_for(
                        MetricCollection
                    ).load_by_parent(
                        workspace.ref_id,
                    )
                    all_metrics = await crown_entity_reader.find_all_entities(
                        Metric,
                        parent_ref_id=metric_collection.ref_id,
                        allow_archived=False,
                        ref_id=filter_metric_ref_ids or NoFilter(),
                    )

                    all_collection_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.METRIC.value, m.ref_id)
                                for m in all_metrics
                            ]
                            if all_metrics
                            else []
                        ),
                    )

                all_collection_inbox_tasks_by_metric_ref_id_and_timeline = {}

                for inbox_task in all_collection_inbox_tasks:
                    all_collection_inbox_tasks_by_metric_ref_id_and_timeline[
                        (inbox_task.owner.ref_id, _timeline_of(inbox_task))
                    ] = inbox_task

                for metric in all_metrics:
                    gen_log_entry = await self._sync_metric(
                        ctx,
                        progress_reporter=progress_reporter,
                        user=user,
                        inbox_task_collection=inbox_task_collection,
                        today=today,
                        period_filter=frozenset(period) if period else None,
                        metric=metric,
                        all_inbox_tasks_by_metric_ref_id_and_timeline=all_collection_inbox_tasks_by_metric_ref_id_and_timeline,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.PRM)
            and SyncTarget.PERSONS in gen_targets
        ):
            async with progress_reporter.section("Generating for persons"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    prm = await uow.get_for(PRM).load_by_parent(
                        workspace.ref_id,
                    )
                    all_persons = await crown_entity_reader.find_all_entities(
                        Person,
                        parent_ref_id=prm.ref_id,
                        allow_archived=False,
                        ref_id=filter_person_ref_ids or NoFilter(),
                    )
                    contact_domain = await uow.get_for(ContactDomain).load_by_parent(
                        workspace.ref_id
                    )
                    # A person has its one contact, made with it and kept with it.
                    all_person_contact_links = await uow.get(
                        ContactLinkRepository
                    ).find_all_generic(
                        parent_ref_id=contact_domain.ref_id,
                        allow_archived=True,
                        owner=[
                            EntityLink.std(NamedEntityTag.PERSON.value, p.ref_id)
                            for p in all_persons
                        ],
                    )
                    person_contact_ref_id_by_person_ref_id = {
                        link.owner.ref_id: link.contacts_ref_ids[0]
                        for link in all_person_contact_links
                    }
                    all_person_contacts = await uow.get_for(Contact).find_all_generic(
                        parent_ref_id=contact_domain.ref_id,
                        allow_archived=True,
                        ref_id=list(person_contact_ref_id_by_person_ref_id.values()),
                    )
                    all_person_contacts_by_ref_id = {
                        contact.ref_id: contact for contact in all_person_contacts
                    }
                    person_contact_name_by_person_ref_id = {
                        person_ref_id: all_person_contacts_by_ref_id[
                            contact_ref_id
                        ].name
                        for person_ref_id, contact_ref_id in person_contact_ref_id_by_person_ref_id.items()
                    }

                    all_catch_up_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.PERSON.value, m.ref_id)
                                for m in all_persons
                            ]
                            if all_persons
                            else []
                        ),
                    )
                    all_occasions = await crown_entity_reader.find_all_entities(
                        Occasion,
                        # Only those of the persons found, none for none.
                        person_ref_id=[p.ref_id for p in all_persons],
                        allow_archived=False,
                    )
                    all_occasion_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(NamedEntityTag.OCCASION.value, o.ref_id)
                                for o in all_occasions
                            ]
                            if all_occasions
                            else []
                        ),
                    )
                    all_occasion_time_event_blocks = await uow.get_for(
                        TimeEventFullDaysBlock
                    ).find_all_generic(
                        parent_ref_id=time_event_domain.ref_id,
                        allow_archived=False,
                        owner=(
                            [
                                EntityLink.std(
                                    NamedEntityTag.OCCASION.value,
                                    o.ref_id,
                                )
                                for o in all_occasions
                            ]
                            if all_occasions
                            else NoFilter()
                        ),
                    )

                all_catch_up_inbox_tasks_by_person_ref_id_and_timeline = {}
                for inbox_task in all_catch_up_inbox_tasks:
                    all_catch_up_inbox_tasks_by_person_ref_id_and_timeline[
                        (inbox_task.owner.ref_id, _timeline_of(inbox_task))
                    ] = inbox_task

                # Its contact can be renamed apart from it, and its tasks and its
                # occasions' carry that name, so the snapshot is what tells.
                persons_to_remake = {
                    person.ref_id
                    for person in all_persons
                    if person.is_sync_pending
                    or not person.synced.same_values_as(
                        person.sync_values(
                            person_contact_name_by_person_ref_id[person.ref_id]
                        )
                    )
                }

                for person in all_persons:
                    person_contact_name = person_contact_name_by_person_ref_id[
                        person.ref_id
                    ]

                    gen_log_entry = await self._sync_person(
                        ctx,
                        progress_reporter=progress_reporter,
                        user=user,
                        inbox_task_collection=inbox_task_collection,
                        today=today,
                        period_filter=frozenset(period) if period else None,
                        person=person,
                        person_contact_name=person_contact_name,
                        remake=person.ref_id in persons_to_remake,
                        all_inbox_tasks_by_person_ref_id_and_timeline=all_catch_up_inbox_tasks_by_person_ref_id_and_timeline,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

            all_occasion_inbox_tasks_by_occasion_ref_id_and_timeline = {}
            for inbox_task in all_occasion_inbox_tasks:
                all_occasion_inbox_tasks_by_occasion_ref_id_and_timeline[
                    (inbox_task.owner.ref_id, _timeline_of(inbox_task))
                ] = inbox_task

            all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date = {}
            for time_event_block in all_occasion_time_event_blocks:
                all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date[
                    (time_event_block.owner.ref_id, time_event_block.start_date)
                ] = time_event_block

            all_persons_by_ref_id = {p.ref_id: p for p in all_persons}

            for occasion in all_occasions:
                person = all_persons_by_ref_id[occasion.person.ref_id]
                person_contact_name = person_contact_name_by_person_ref_id[
                    person.ref_id
                ]

                # Its tasks carry its person's name too, so a person waiting
                # to sync has them made again with it.
                if occasion.is_sync_pending or person.ref_id in persons_to_remake:
                    gen_log_entry = await self._remake_existing_occasion_tasks(
                        ctx,
                        person=person,
                        person_contact_name=person_contact_name,
                        occasion=occasion,
                        all_inbox_tasks_by_occasion_ref_id_and_timeline=all_occasion_inbox_tasks_by_occasion_ref_id_and_timeline,
                        all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date=all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date,
                        gen_log_entry=gen_log_entry,
                    )

                for idx in range(5):
                    gen_log_entry = await self._generate_time_event_block_for_occasion(
                        ctx,
                        progress_reporter=progress_reporter,
                        time_event_domain=time_event_domain,
                        today=today.add_days(idx * 365),
                        occasion=occasion,
                        all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date=all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

                    gen_log_entry = await self._generate_inbox_task_for_occasion(
                        ctx,
                        progress_reporter=progress_reporter,
                        user=user,
                        inbox_task_collection=inbox_task_collection,
                        today=today.add_days(idx * 365),
                        person=person,
                        person_contact_name=person_contact_name,
                        occasion=occasion,
                        all_inbox_tasks_by_occasion_ref_id_and_timeline=all_occasion_inbox_tasks_by_occasion_ref_id_and_timeline,
                        gen_even_if_not_modified=gen_even_if_not_modified,
                        gen_log_entry=gen_log_entry,
                    )

                await self._mark_occasion_synced(ctx, occasion)

        if (
            workspace.is_feature_available(WorkspaceFeature.SLACK_TASKS)
            and SyncTarget.SLACK_TASKS in gen_targets
        ):
            async with progress_reporter.section("Generating for Slack tasks"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    push_integration_group = await uow.get_for(
                        PushIntegrationGroup
                    ).load_by_parent(
                        workspace.ref_id,
                    )
                    slack_collection = await uow.get_for(
                        SlackTaskCollection
                    ).load_by_parent(
                        push_integration_group.ref_id,
                    )

                    all_slack_tasks = await crown_entity_reader.find_all_entities(
                        SlackTask,
                        parent_ref_id=slack_collection.ref_id,
                        allow_archived=False,
                        ref_id=filter_slack_task_ref_ids or NoFilter(),
                    )
                    all_slack_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(
                                    NamedEntityTag.SLACK_TASK.value, st.ref_id
                                )
                                for st in all_slack_tasks
                            ]
                            if all_slack_tasks
                            else []
                        ),
                    )

                all_inbox_tasks_by_slack_task_ref_id = {
                    it.owner.ref_id: it for it in all_slack_inbox_tasks
                }
                for slack_task in all_slack_tasks:
                    gen_log_entry = (
                        await self._generate_slack_inbox_task_for_slack_task(
                            ctx,
                            progress_reporter=progress_reporter,
                            slack_task=slack_task,
                            inbox_task_collection=inbox_task_collection,
                            all_inbox_tasks_by_slack_task_ref_id=typing.cast(
                                dict[EntityId, InboxTask],
                                all_inbox_tasks_by_slack_task_ref_id,
                            ),
                            gen_even_if_not_modified=gen_even_if_not_modified,
                            gen_log_entry=gen_log_entry,
                        )
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.EMAIL_TASKS)
            and SyncTarget.EMAIL_TASKS in gen_targets
        ):
            async with progress_reporter.section("Generating for email tasks"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    crown_entity_reader = AclCrownEntityReader(uow, user.ref_id)
                    push_integration_group = await uow.get_for(
                        PushIntegrationGroup
                    ).load_by_parent(
                        workspace.ref_id,
                    )
                    email_collection = await uow.get_for(
                        EmailTaskCollection
                    ).load_by_parent(
                        push_integration_group.ref_id,
                    )

                    all_email_tasks = await crown_entity_reader.find_all_entities(
                        EmailTask,
                        parent_ref_id=email_collection.ref_id,
                        allow_archived=False,
                        ref_id=filter_email_task_ref_ids or NoFilter(),
                    )
                    all_email_inbox_tasks = await uow.get_for(
                        InboxTask
                    ).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=(
                            [
                                EntityLink.std(
                                    NamedEntityTag.EMAIL_TASK.value, st.ref_id
                                )
                                for st in all_email_tasks
                            ]
                            if all_email_tasks
                            else []
                        ),
                    )

                all_inbox_tasks_by_email_task_ref_id = {
                    it.owner.ref_id: it for it in all_email_inbox_tasks
                }
                for email_task in all_email_tasks:
                    gen_log_entry = (
                        await self._generate_email_inbox_task_for_email_task(
                            ctx,
                            progress_reporter=progress_reporter,
                            email_task=email_task,
                            inbox_task_collection=inbox_task_collection,
                            all_inbox_tasks_by_email_task_ref_id=typing.cast(
                                dict[EntityId, InboxTask],
                                all_inbox_tasks_by_email_task_ref_id,
                            ),
                            gen_even_if_not_modified=gen_even_if_not_modified,
                            gen_log_entry=gen_log_entry,
                        )
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.LIFE_PLAN)
            and SyncTarget.LIFE_PLAN_EVAL in gen_targets
        ):
            async with progress_reporter.section("Generating life plan eval tasks"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    all_eval_tasks = await uow.get(
                        InboxTaskRepository
                    ).find_all_for_parent_link_namespaces(
                        parent_ref_id=inbox_task_collection.ref_id,
                        parent_link_namespaces=[LIFE_PLAN_EVAL],
                        allow_archived=True,
                    )

                all_eval_tasks_by_timeline: dict[str, InboxTask] = {}
                for inbox_task in all_eval_tasks:
                    all_eval_tasks_by_timeline[_timeline_of(inbox_task)] = inbox_task

                gen_log_entry = await self._generate_eval_tasks_for_life_plan(
                    ctx,
                    progress_reporter=progress_reporter,
                    inbox_task_collection=inbox_task_collection,
                    today=today,
                    period_filter=frozenset(period) if period else None,
                    life_plan=life_plan,
                    all_eval_tasks_by_timeline=all_eval_tasks_by_timeline,
                    gen_even_if_not_modified=gen_even_if_not_modified,
                    gen_log_entry=gen_log_entry,
                )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            gen_log_entry = gen_log_entry.close(ctx)
            gen_log_entry = await uow.get_for(GenLogEntry).save(gen_log_entry)

    async def _generate_time_plans_and_planning_tasks_for_time_plan_domain(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        workspace: Workspace,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        note_collection: NoteCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        time_plan_domain: TimePlanDomain,
        all_time_plans_by_timeline: dict[str, TimePlan],
        all_inbox_tasks_by_timeline: dict[str, InboxTask],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        for period in time_plan_domain.periods:
            if period_filter is not None and period not in period_filter:
                continue

            if time_plan_domain.generation_approach.should_do_nothing:
                continue

            real_today = today.add_days(
                time_plan_domain.generation_in_advance_days[period]
            )

            schedule = schedules.get_schedule(
                period,
                EntityName(f"Make {period.value} plan for"),
                real_today.to_timestamp_at_end_of_day(),
            )

            found_time_plan = all_time_plans_by_timeline.get(schedule.timeline, None)
            found_planning_task = all_inbox_tasks_by_timeline.get(
                schedule.timeline, None
            )

            if (
                found_time_plan
                and found_time_plan.source is not TimePlanSource.GENERATED
            ):
                continue

            # Anything but no generation makes the plan.
            if found_time_plan:
                if (
                    not gen_even_if_not_modified
                    and found_time_plan.last_modified_time
                    >= time_plan_domain.last_modified_time
                ):
                    continue

                found_time_plan = found_time_plan.update_link_to_time_plan_domain(
                    ctx,
                    right_now=real_today,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    await uow.get_for(TimePlan).save(found_time_plan)
                    await progress_reporter.mark_updated(found_time_plan)
                gen_log_entry = gen_log_entry.add_entity_updated(
                    ctx,
                    found_time_plan,
                )
            else:
                time_plan = TimePlan.new_time_plan_generated(
                    ctx,
                    time_plan_domain_ref_id=time_plan_domain.ref_id,
                    right_now=real_today,
                    period=period,
                    timeline=schedule.timeline,
                    start_date=schedule.first_day,
                    end_date=schedule.end_day,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    time_plan = await AclCrownEntityWriter(
                        self._concept_registry
                    ).create_entity(
                        ctx,
                        uow,
                        progress_reporter,
                        user.ref_id,
                        time_plan,
                    )
                gen_log_entry = gen_log_entry.add_entity_created(
                    ctx,
                    time_plan,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    new_note = await BuildTimePlanNoteService().do_it(
                        ctx,
                        uow,
                        workspace=workspace,
                        time_plan_domain=time_plan_domain,
                        note_collection_ref_id=note_collection.ref_id,
                        time_plan=time_plan,
                    )
                    new_note = await uow.get_for(Note).create(new_note)

                found_time_plan = time_plan

            if time_plan_domain.generation_approach.should_generate_a_planning_task:
                # A domain that makes planning tasks has their parameters.
                gen_params = cast(
                    RecurringTaskGenParams, time_plan_domain.planning_task_gen_params
                )

                if found_planning_task:
                    if (
                        not gen_even_if_not_modified
                        and found_planning_task.last_modified_time
                        >= time_plan_domain.last_modified_time
                    ):
                        continue

                    found_planning_task = found_planning_task.update_link_to_time_plan(
                        ctx,
                        eisen=gen_params.eisen,
                        difficulty=gen_params.difficulty,
                        due_date=cast(TimePlan, found_time_plan).start_date,
                    )

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        await uow.get_for(InboxTask).save(found_planning_task)
                    gen_log_entry = gen_log_entry.add_entity_updated(
                        ctx,
                        found_planning_task,
                    )
                else:
                    inbox_task = InboxTask.new_inbox_task_for_time_plan(
                        ctx,
                        inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                        name=schedule.full_name,
                        eisen=gen_params.eisen,
                        difficulty=gen_params.difficulty,
                        actionable_date=schedule.actionable_date,
                        due_date=cast(TimePlan, found_time_plan).start_date,
                        time_plan_ref_id=cast(TimePlan, found_time_plan).ref_id,
                        recurring_task_timeline=schedule.timeline,
                        recurring_task_gen_right_now=real_today.to_timestamp_at_end_of_day(),
                    )

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        inbox_task = await uow.get_for(InboxTask).create(inbox_task)
                    gen_log_entry = gen_log_entry.add_entity_created(
                        ctx,
                        inbox_task,
                    )

        return gen_log_entry

    async def _generate_inbox_tasks_for_habit(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        habit: Habit,
        all_inbox_tasks_by_habit_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            list[InboxTask],
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        if period_filter is not None and habit.gen_params.period not in period_filter:
            return gen_log_entry

        gen_log_entry = await self._generate_inbox_tasks_for_habit_in_period(
            ctx,
            progress_reporter=progress_reporter,
            inbox_task_collection=inbox_task_collection,
            today=today,
            habit=habit,
            all_inbox_tasks_by_habit_ref_id_and_timeline=all_inbox_tasks_by_habit_ref_id_and_timeline,
            gen_even_if_not_modified=gen_even_if_not_modified,
            gen_log_entry=gen_log_entry,
        )
        await self._mark_habit_synced(ctx, habit)
        return gen_log_entry

    async def _mark_habit_synced(self, ctx: DomainContext, habit: Habit) -> None:
        """Note that the habit's tasks are now made from what it was when loaded.

        It is loaded again first: if it was changed since the gen loaded it,
        its tasks were made from older values, and it stays pending.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            fresh = await uow.get_for(Habit).load_by_id(habit.ref_id)
            if not fresh.sync_values().same_values_as(habit.sync_values()):
                return
            synced = fresh.mark_synced(ctx)
            if synced is not fresh:
                await uow.get_for(Habit).save(synced)

    async def _generate_inbox_tasks_for_habit_in_period(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        habit: Habit,
        all_inbox_tasks_by_habit_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            list[InboxTask],
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        if habit.suspended:
            return gen_log_entry

        schedule = schedules.get_schedule(
            habit.gen_params.period,
            habit.name,
            today.to_timestamp_at_end_of_day(),
            habit.gen_params.skip_rule,
            habit.gen_params.actionable_from_day,
            habit.gen_params.actionable_from_month,
            habit.gen_params.due_at_day,
            habit.gen_params.due_at_month,
        )

        if not schedule.should_keep:
            return gen_log_entry

        all_found_tasks_by_repeat_index: dict[int, InboxTask] = {
            cast(int, ft.recurring_repeat_index): ft
            for ft in all_inbox_tasks_by_habit_ref_id_and_timeline.get(
                (habit.ref_id, schedule.timeline),
                [],
            )
        }
        repeat_idx_to_keep: set[int] = set()

        task_ranges: Sequence[tuple[ADate | None, ADate]]
        if habit.repeats_in_period_count is not None:
            # A habit that repeats in its period says how.
            task_ranges = cast(
                HabitRepeatsStrategy, habit.repeats_strategy
            ).spread_tasks(
                start_date=schedule.first_day,
                end_date=schedule.end_day,
                repeats_in_period=habit.repeats_in_period_count,
            )
        else:
            task_ranges = [(schedule.actionable_date, schedule.due_date)]

        remaining_tasks: set[InboxTask] = set()

        for task_idx in range(habit.repeats_in_period_count or 1):
            found_task = all_found_tasks_by_repeat_index.get(task_idx, None)

            if found_task:
                repeat_idx_to_keep.add(task_idx)
                # A habit in sync made its tasks from what it is now. A
                # pending one did not, whenever its tasks last changed: a task
                # marked done after the habit was edited still takes the edit.
                if not gen_even_if_not_modified and not habit.is_sync_pending:
                    remaining_tasks.add(found_task)
                    continue

                found_task = found_task.update_link_to_habit(
                    ctx,
                    name=schedule.full_name,
                    timeline=schedule.timeline,
                    is_key=habit.is_key,
                    repeat_index=task_idx,
                    repeats_in_period_count=habit.repeats_in_period_count,
                    actionable_date=task_ranges[task_idx][0],
                    due_date=task_ranges[task_idx][1],
                    eisen=habit.gen_params.eisen,
                    difficulty=habit.gen_params.difficulty,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    found_task = await uow.get_for(InboxTask).save(found_task)

                remaining_tasks.add(found_task)
                gen_log_entry = gen_log_entry.add_entity_updated(
                    ctx,
                    found_task,
                )
            else:
                inbox_task = InboxTask.new_inbox_task_for_habit(
                    ctx,
                    inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                    name=schedule.full_name,
                    habit_ref_id=habit.ref_id,
                    recurring_task_timeline=schedule.timeline,
                    recurring_task_repeat_index=task_idx,
                    recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                    is_key=habit.is_key,
                    eisen=habit.gen_params.eisen,
                    difficulty=habit.gen_params.difficulty,
                    actionable_date=task_ranges[task_idx][0],
                    due_date=task_ranges[task_idx][1],
                    repeats_in_period_count=habit.repeats_in_period_count,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    inbox_task = await uow.get_for(InboxTask).create(inbox_task)

                remaining_tasks.add(inbox_task)
                gen_log_entry = gen_log_entry.add_entity_created(
                    ctx,
                    inbox_task,
                )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            inbox_task_remove_service = InboxTaskRemoveService()
            for task in all_found_tasks_by_repeat_index.values():
                if task.recurring_repeat_index in repeat_idx_to_keep:
                    continue
                await inbox_task_remove_service.do_it(ctx, uow, progress_reporter, task)
                gen_log_entry = gen_log_entry.add_entity_removed(
                    ctx,
                    task,
                )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            streak_recorder_service = HabitStreakRecorderService()
            await streak_recorder_service.upsert(
                ctx=ctx,
                uow=uow,
                today=today,
                habit=habit,
                inbox_tasks=remaining_tasks,
            )

        return gen_log_entry

    async def _generate_inbox_tasks_for_chore(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        workspace: Workspace,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        all_vacations: list[Vacation],
        chore: Chore,
        all_inbox_tasks_by_chore_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        if period_filter is not None and chore.gen_params.period not in period_filter:
            return gen_log_entry

        gen_log_entry = await self._generate_inbox_tasks_for_chore_in_period(
            ctx,
            workspace=workspace,
            inbox_task_collection=inbox_task_collection,
            today=today,
            all_vacations=all_vacations,
            chore=chore,
            all_inbox_tasks_by_chore_ref_id_and_timeline=all_inbox_tasks_by_chore_ref_id_and_timeline,
            gen_even_if_not_modified=gen_even_if_not_modified,
            gen_log_entry=gen_log_entry,
        )
        await self._mark_chore_synced(ctx, chore)
        return gen_log_entry

    async def _mark_chore_synced(self, ctx: DomainContext, chore: Chore) -> None:
        """Note that the chore's tasks are now made from what it was when loaded.

        It is loaded again first: if it was changed since the gen loaded it,
        its tasks were made from older values, and it stays pending.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            fresh = await uow.get_for(Chore).load_by_id(chore.ref_id)
            if not fresh.sync_values().same_values_as(chore.sync_values()):
                return
            synced = fresh.mark_synced(ctx)
            if synced is not fresh:
                await uow.get_for(Chore).save(synced)

    async def _generate_inbox_tasks_for_chore_in_period(
        self,
        ctx: DomainContext,
        workspace: Workspace,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        all_vacations: list[Vacation],
        chore: Chore,
        all_inbox_tasks_by_chore_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        if chore.suspended:
            return gen_log_entry

        schedule = schedules.get_schedule(
            chore.gen_params.period,
            chore.name,
            today.to_timestamp_at_end_of_day(),
            chore.gen_params.skip_rule,
            chore.gen_params.actionable_from_day,
            chore.gen_params.actionable_from_month,
            chore.gen_params.due_at_day,
            chore.gen_params.due_at_month,
        )

        if workspace.is_feature_available(WorkspaceFeature.VACATIONS):
            if not chore.must_do:
                for vacation in all_vacations:
                    if vacation.is_in_vacation(schedule.first_day, schedule.end_day):
                        return gen_log_entry

        if not chore.is_in_active_interval(schedule.first_day, schedule.end_day):
            return gen_log_entry

        if not schedule.should_keep:
            return gen_log_entry

        found_task = all_inbox_tasks_by_chore_ref_id_and_timeline.get(
            (chore.ref_id, schedule.timeline),
            None,
        )

        if found_task:
            # A chore in sync made its task from what it is now. A pending one
            # did not, whenever its task last changed: a task marked done after
            # the chore was edited still takes the edit.
            if not gen_even_if_not_modified and not chore.is_sync_pending:
                return gen_log_entry

            found_task = found_task.update_link_to_chore(
                ctx,
                name=schedule.full_name,
                timeline=schedule.timeline,
                is_key=chore.is_key,
                actionable_date=schedule.actionable_date,
                due_date=schedule.due_date,
                eisen=chore.gen_params.eisen,
                difficulty=chore.gen_params.difficulty,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_chore(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                name=schedule.full_name,
                chore_ref_id=chore.ref_id,
                recurring_task_timeline=schedule.timeline,
                recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                is_key=chore.is_key,
                eisen=chore.gen_params.eisen,
                difficulty=chore.gen_params.difficulty,
                actionable_date=schedule.actionable_date,
                due_date=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _generate_journals_and_writing_tasks_for_journal_collection(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        workspace: Workspace,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        note_collection: NoteCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        journal_collection: JournalCollection,
        all_journals_by_timeline: dict[str, Journal],
        all_writing_tasks_by_timeline: dict[str, InboxTask],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        for period in journal_collection.periods:
            if period_filter is not None and period not in period_filter:
                continue

            if journal_collection.generation_approach.should_do_nothing:
                continue

            real_today = today.add_days(
                journal_collection.generation_in_advance_days.get(period, 0)
            )

            schedule = schedules.get_schedule(
                period,
                EntityName(f"Write {period.value} journal for"),
                real_today.to_timestamp_at_end_of_day(),
            )

            found_journal = all_journals_by_timeline.get(schedule.timeline, None)
            found_writing_task = all_writing_tasks_by_timeline.get(
                schedule.timeline, None
            )

            if found_journal and found_journal.source is not JournalSource.GENERATED:
                continue

            # Anything but no generation makes the journal.
            if found_journal:
                if (
                    not gen_even_if_not_modified
                    and found_journal.last_modified_time
                    >= journal_collection.last_modified_time
                ):
                    continue

                found_journal = found_journal.update_link_to_journal_collection(
                    ctx,
                    right_now=real_today,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    await uow.get_for(Journal).save(found_journal)
                    await progress_reporter.mark_updated(found_journal)
                gen_log_entry = gen_log_entry.add_entity_updated(
                    ctx,
                    found_journal,
                )
            else:
                journal = Journal.new_journal_generated(
                    ctx,
                    journal_collection_ref_id=journal_collection.ref_id,
                    right_now=real_today,
                    period=period,
                    timeline=schedule.timeline,
                )

                # The journal, its note, and its stats record are created
                # in a single unit of work. Splitting them would let a
                # failure in between leave behind a journal without stats,
                # which then breaks loading it and computing stats for it.
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    journal = await AclCrownEntityWriter(
                        self._concept_registry
                    ).create_entity(
                        ctx,
                        uow,
                        progress_reporter,
                        user.ref_id,
                        journal,
                    )
                    await progress_reporter.mark_created(journal)

                    new_note = await BuildJournalNoteService().do_it(
                        ctx,
                        uow,
                        workspace=workspace,
                        journal_collection=journal_collection,
                        note_collection_ref_id=note_collection.ref_id,
                        journal=journal,
                    )
                    new_note = await uow.get_for(Note).create(new_note)

                    new_journal_stats = JournalStats.new_stats(
                        ctx,
                        journal_ref_id=journal.ref_id,
                        today=real_today,
                        period=period,
                        sources=workspace.infer_sources_for_enabled_features(None),
                    )
                    new_journal_stats = await uow.get(JournalStatsRepository).create(
                        new_journal_stats
                    )

                gen_log_entry = gen_log_entry.add_entity_created(
                    ctx,
                    journal,
                )

                found_journal = journal

            if journal_collection.generation_approach.should_generate_a_writing_task:
                # A collection that makes writing tasks has their parameters.
                gen_params = cast(
                    RecurringTaskGenParams, journal_collection.writing_task_gen_params
                )

                if found_writing_task:
                    if (
                        not gen_even_if_not_modified
                        and found_writing_task.last_modified_time
                        >= journal_collection.last_modified_time
                    ):
                        continue

                    found_writing_task = found_writing_task.update_link_to_journal(
                        ctx,
                        eisen=gen_params.eisen,
                        difficulty=gen_params.difficulty,
                        due_date=schedule.due_date,
                    )

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        await uow.get_for(InboxTask).save(found_writing_task)
                    gen_log_entry = gen_log_entry.add_entity_updated(
                        ctx,
                        found_writing_task,
                    )
                else:
                    inbox_task = InboxTask.new_inbox_task_for_journal(
                        ctx,
                        inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                        name=schedule.full_name,
                        eisen=gen_params.eisen,
                        difficulty=gen_params.difficulty,
                        actionable_date=schedule.due_date.add_days(
                            -journal_collection.generation_in_advance_days[period]
                        ),
                        due_date=schedule.due_date,
                        journal_ref_id=cast(Journal, found_journal).ref_id,
                        recurring_task_timeline=schedule.timeline,
                        recurring_task_gen_right_now=real_today.to_timestamp_at_end_of_day(),
                    )

                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        inbox_task = await uow.get_for(InboxTask).create(inbox_task)
                    gen_log_entry = gen_log_entry.add_entity_created(
                        ctx,
                        inbox_task,
                    )

        return gen_log_entry

    async def _sync_metric(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        metric: Metric,
        all_inbox_tasks_by_metric_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        """Make the metric's collection tasks, and bring the old ones in line.

        A metric that changed since its tasks were made has them all made again
        from it, every period's, or archived if it collects no more; then it is
        in sync (ADR 0029).
        """
        collection_params = metric.collection_params
        if (
            period_filter is not None
            and collection_params is not None
            and collection_params.period not in period_filter
        ):
            return gen_log_entry

        if metric.is_sync_pending:
            gen_log_entry = await self._remake_existing_recurring_tasks(
                ctx,
                owner=EntityLink.std(NamedEntityTag.METRIC.value, metric.ref_id),
                name=metric.name,
                params=collection_params,
                relink=InboxTask.update_link_to_metric,
                all_inbox_tasks_by_owner_ref_id_and_timeline=all_inbox_tasks_by_metric_ref_id_and_timeline,
                gen_log_entry=gen_log_entry,
            )

        if collection_params is not None:
            gen_log_entry = await self._generate_collection_inbox_tasks_for_metric(
                ctx,
                progress_reporter=progress_reporter,
                user=user,
                inbox_task_collection=inbox_task_collection,
                today=today,
                period_filter=period_filter,
                metric=metric,
                collection_params=collection_params,
                all_inbox_tasks_by_metric_ref_id_and_timeline=all_inbox_tasks_by_metric_ref_id_and_timeline,
                gen_even_if_not_modified=gen_even_if_not_modified,
                gen_log_entry=gen_log_entry,
            )

        await self._mark_metric_synced(ctx, metric)
        return gen_log_entry

    async def _mark_metric_synced(self, ctx: DomainContext, metric: Metric) -> None:
        """Note that the metric's tasks are now made from what it was when loaded.

        It is loaded again first: if it was changed since the gen loaded it,
        its tasks were made from older values, and it stays pending.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            fresh = await uow.get_for(Metric).load_by_id(metric.ref_id)
            if not fresh.sync_values().same_values_as(metric.sync_values()):
                return
            synced = fresh.mark_synced(ctx)
            if synced is not fresh:
                await uow.get_for(Metric).save(synced)

    async def _remake_existing_recurring_tasks(
        self,
        ctx: DomainContext,
        owner: EntityLink,
        name: EntityName,
        params: RecurringTaskGenParams | None,
        relink: "_Relink",
        all_inbox_tasks_by_owner_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        """Make an owner's existing tasks again from what it is now, every period's.

        With no params it makes no more tasks, and those it has are archived.
        The tasks kept for the gen are the ones saved, under their new period
        if it changed, so it goes on from them.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(allow_archived=True, owner=owner)
            for key in [
                key
                for key in all_inbox_tasks_by_owner_ref_id_and_timeline
                if key[0] == owner.ref_id
            ]:
                del all_inbox_tasks_by_owner_ref_id_and_timeline[key]
            for inbox_task in inbox_tasks:
                if params is None:
                    if inbox_task.archived:
                        continue
                    inbox_task = inbox_task.mark_archived(
                        ctx, JupiterArchivalReason.USER
                    )
                else:
                    schedule = schedules.get_schedule(
                        params.period,
                        name,
                        typing.cast(Timestamp, inbox_task.recurring_gen_right_now),
                        None,
                        params.actionable_from_day,
                        params.actionable_from_month,
                        params.due_at_day,
                        params.due_at_month,
                    )
                    inbox_task = relink(
                        inbox_task,
                        ctx,
                        schedule.full_name,
                        schedule.timeline,
                        params.eisen,
                        params.difficulty,
                        schedule.actionable_date,
                        schedule.due_date,
                    )
                inbox_task = await uow.get_for(InboxTask).save(inbox_task)
                # The newest of a period's tasks is the one the gen goes on from.
                all_inbox_tasks_by_owner_ref_id_and_timeline.setdefault(
                    (owner.ref_id, _timeline_of(inbox_task)), inbox_task
                )
                gen_log_entry = gen_log_entry.add_entity_updated(ctx, inbox_task)
        return gen_log_entry

    async def _generate_collection_inbox_tasks_for_metric(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        metric: Metric,
        collection_params: RecurringTaskGenParams,
        all_inbox_tasks_by_metric_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        # The period filter was already checked, by _sync_metric.
        schedule = schedules.get_schedule(
            typing.cast(RecurringTaskPeriod, collection_params.period),
            metric.name,
            today.to_timestamp_at_end_of_day(),
            None,
            collection_params.actionable_from_day,
            collection_params.actionable_from_month,
            collection_params.due_at_day,
            collection_params.due_at_month,
        )

        found_task = all_inbox_tasks_by_metric_ref_id_and_timeline.get(
            (metric.ref_id, schedule.timeline),
            None,
        )

        if found_task:
            if (
                not gen_even_if_not_modified
                and found_task.last_modified_time >= metric.last_modified_time
            ):
                return gen_log_entry

            found_task = found_task.update_link_to_metric(
                ctx,
                name=schedule.full_name,
                recurring_timeline=schedule.timeline,
                eisen=collection_params.eisen,
                difficulty=collection_params.difficulty,
                actionable_date=schedule.actionable_date,
                due_time=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_metric_collection(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                name=schedule.full_name,
                metric_ref_id=metric.ref_id,
                recurring_task_timeline=schedule.timeline,
                recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                eisen=collection_params.eisen,
                difficulty=collection_params.difficulty,
                actionable_date=schedule.actionable_date,
                due_date=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _sync_person(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        person: Person,
        person_contact_name: ContactName,
        remake: bool,
        all_inbox_tasks_by_person_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        """Make the person's catch up tasks, and bring the old ones in line.

        A person that changed since its tasks were made (`remake`) has them all
        made again from it, every period's, or archived if it has no catch ups
        any more; then it is in sync (ADR 0029). Its occasions' tasks follow,
        after.
        """
        catch_up_params = person.catch_up_params
        if (
            period_filter is not None
            and catch_up_params is not None
            and catch_up_params.period not in period_filter
        ):
            return gen_log_entry

        if remake:
            gen_log_entry = await self._remake_existing_recurring_tasks(
                ctx,
                owner=EntityLink.std(NamedEntityTag.PERSON.value, person.ref_id),
                name=person_contact_name,
                params=catch_up_params,
                relink=InboxTask.update_link_to_person_catch_up,
                all_inbox_tasks_by_owner_ref_id_and_timeline=all_inbox_tasks_by_person_ref_id_and_timeline,
                gen_log_entry=gen_log_entry,
            )

        if catch_up_params is not None:
            gen_log_entry = await self._generate_catch_up_inbox_tasks_for_person(
                ctx,
                progress_reporter=progress_reporter,
                user=user,
                inbox_task_collection=inbox_task_collection,
                today=today,
                period_filter=period_filter,
                person=person,
                person_contact_name=person_contact_name,
                catch_up_params=catch_up_params,
                all_inbox_tasks_by_person_ref_id_and_timeline=all_inbox_tasks_by_person_ref_id_and_timeline,
                gen_even_if_not_modified=gen_even_if_not_modified,
                gen_log_entry=gen_log_entry,
            )

        await self._mark_person_synced(ctx, person, person_contact_name)
        return gen_log_entry

    async def _mark_person_synced(
        self, ctx: DomainContext, person: Person, person_contact_name: ContactName
    ) -> None:
        """Note that the person's tasks are now made from what it was when loaded.

        It is loaded again first: if it was changed since the gen loaded it,
        its tasks were made from older values, and it stays pending. Its name is
        its contact's, as the gen loaded it.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            fresh = await uow.get_for(Person).load_by_id(person.ref_id)
            if not fresh.sync_values(person_contact_name).same_values_as(
                person.sync_values(person_contact_name)
            ):
                return
            synced = fresh.mark_synced(ctx, person_contact_name)
            if synced is not fresh:
                await uow.get_for(Person).save(synced)

    async def _remake_existing_occasion_tasks(
        self,
        ctx: DomainContext,
        person: Person,
        person_contact_name: ContactName,
        occasion: Occasion,
        all_inbox_tasks_by_occasion_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date: dict[
            tuple[EntityId, ADate],
            TimeEventFullDaysBlock,
        ],
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        """Make an occasion's tasks, of every year, and its blocks again from it.

        As its update used to. The ones kept for the gen are the ones saved,
        under their new day if it moved, so it goes on from them.
        """
        owner = EntityLink.std(NamedEntityTag.OCCASION.value, occasion.ref_id)
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            inbox_tasks = await uow.get(
                InboxTaskRepository
            ).find_all_for_owner_created_desc(allow_archived=True, owner=owner)
            for inbox_task in inbox_tasks:
                schedule = schedules.get_schedule(
                    RecurringTaskPeriod.YEARLY,
                    occasion.name,
                    typing.cast(Timestamp, inbox_task.recurring_gen_right_now),
                    None,
                    None,
                    None,
                    RecurringTaskDueAtDay.build(
                        RecurringTaskPeriod.YEARLY, occasion.date.day
                    ),
                    RecurringTaskDueAtMonth.build(
                        RecurringTaskPeriod.YEARLY, occasion.date.month
                    ),
                )
                inbox_task = inbox_task.update_link_to_person_occasion(
                    ctx,
                    name=schedule.full_name,
                    recurring_timeline=schedule.timeline,
                    occasion_kind=occasion.kind,
                    occasion_person_name=person_contact_name,
                    preparation_days_cnt=person.preparation_days_cnt_for_birthday,
                    due_time=schedule.due_date,
                )
                inbox_task = await uow.get_for(InboxTask).save(inbox_task)
                all_inbox_tasks_by_occasion_ref_id_and_timeline[
                    (occasion.ref_id, _timeline_of(inbox_task))
                ] = inbox_task
                gen_log_entry = gen_log_entry.add_entity_updated(ctx, inbox_task)

            for key in [
                key
                for key in all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date
                if key[0] == occasion.ref_id
            ]:
                block = all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date.pop(
                    key
                )
                block = block.update_for_person_occasion(
                    ctx, occasion_date=occasion.date_in_year(block.start_date)
                )
                block = await uow.get_for(TimeEventFullDaysBlock).save(block)
                all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date[
                    (occasion.ref_id, block.start_date)
                ] = block
        return gen_log_entry

    async def _mark_occasion_synced(
        self, ctx: DomainContext, occasion: Occasion
    ) -> None:
        """Note that the occasion's tasks are now made from what it was when loaded.

        It is loaded again first: if it was changed since the gen loaded it,
        its tasks were made from older values, and it stays pending.
        """
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            fresh = await uow.get_for(Occasion).load_by_id(occasion.ref_id)
            if not fresh.sync_values().same_values_as(occasion.sync_values()):
                return
            synced = fresh.mark_synced(ctx)
            if synced is not fresh:
                await uow.get_for(Occasion).save(synced)

    async def _generate_catch_up_inbox_tasks_for_person(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        person: Person,
        person_contact_name: ContactName,
        catch_up_params: RecurringTaskGenParams,
        all_inbox_tasks_by_person_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        # The period filter was already checked, by _sync_person.
        schedule = schedules.get_schedule(
            typing.cast(RecurringTaskPeriod, catch_up_params.period),
            person_contact_name,
            today.to_timestamp_at_end_of_day(),
            None,
            catch_up_params.actionable_from_day,
            catch_up_params.actionable_from_month,
            catch_up_params.due_at_day,
            catch_up_params.due_at_month,
        )

        found_task = all_inbox_tasks_by_person_ref_id_and_timeline.get(
            (person.ref_id, schedule.timeline),
            None,
        )

        if found_task:
            if (
                not gen_even_if_not_modified
                and found_task.last_modified_time >= person.last_modified_time
            ):
                return gen_log_entry

            found_task = found_task.update_link_to_person_catch_up(
                ctx,
                name=schedule.full_name,
                recurring_timeline=schedule.timeline,
                eisen=catch_up_params.eisen,
                difficulty=catch_up_params.difficulty,
                actionable_date=schedule.actionable_date,
                due_time=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_person_catch_up(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                name=schedule.full_name,
                person_ref_id=person.ref_id,
                recurring_task_timeline=schedule.timeline,
                recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                eisen=catch_up_params.eisen,
                difficulty=catch_up_params.difficulty,
                actionable_date=schedule.actionable_date,
                due_date=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _generate_time_event_block_for_occasion(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        time_event_domain: TimeEventDomain,
        today: ADate,
        occasion: Occasion,
        all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date: dict[
            tuple[EntityId, ADate],
            TimeEventFullDaysBlock,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        found_block = (
            all_occasion_time_event_blocks_by_occasion_ref_id_and_start_date.get(
                (occasion.ref_id, occasion.date_in_year(today)), None
            )
        )

        if found_block:
            if (
                not gen_even_if_not_modified
                and found_block.last_modified_time >= occasion.last_modified_time
            ):
                return gen_log_entry

            found_block = found_block.update_for_person_occasion(
                ctx,
                occasion_date=occasion.date_in_year(today),
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(TimeEventFullDaysBlock).save(found_block)
        else:
            found_block = TimeEventFullDaysBlock.new_time_event_for_person_occasion(
                ctx,
                time_event_domain_ref_id=time_event_domain.ref_id,
                occasion_ref_id=occasion.ref_id,
                occasion_date=occasion.date_in_year(today),
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                found_block = await uow.get_for(TimeEventFullDaysBlock).create(
                    found_block
                )

        return gen_log_entry

    async def _generate_inbox_task_for_occasion(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        person: Person,
        person_contact_name: ContactName,
        occasion: Occasion,
        all_inbox_tasks_by_occasion_ref_id_and_timeline: dict[
            tuple[EntityId, str],
            InboxTask,
        ],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        schedule = schedules.get_schedule(
            RecurringTaskPeriod.YEARLY,
            occasion.name,
            today.to_timestamp_at_end_of_day(),
            None,
            None,
            None,
            RecurringTaskDueAtDay.build(
                RecurringTaskPeriod.YEARLY,
                occasion.date.day,
            ),
            RecurringTaskDueAtMonth.build(
                RecurringTaskPeriod.YEARLY,
                occasion.date.month,
            ),
        )

        found_task = all_inbox_tasks_by_occasion_ref_id_and_timeline.get(
            (occasion.ref_id, schedule.timeline),
            None,
        )

        if found_task:
            if (
                not gen_even_if_not_modified
                and found_task.last_modified_time >= occasion.last_modified_time
            ):
                return gen_log_entry

            found_task = found_task.update_link_to_person_occasion(
                ctx,
                name=schedule.full_name,
                recurring_timeline=schedule.timeline,
                occasion_kind=occasion.kind,
                occasion_person_name=person_contact_name,
                preparation_days_cnt=person.preparation_days_cnt_for_birthday,
                due_time=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_person_occasion(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                name=schedule.full_name,
                occasion_kind=occasion.kind,
                occasion_person_name=person_contact_name,
                occasion_ref_id=occasion.ref_id,
                recurring_task_timeline=schedule.timeline,
                preparation_days_cnt=person.preparation_days_cnt_for_birthday,
                recurring_task_gen_right_now=today.to_timestamp_at_end_of_day(),
                due_date=schedule.due_date,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _generate_slack_inbox_task_for_slack_task(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        slack_task: SlackTask,
        inbox_task_collection: InboxTaskCollection,
        all_inbox_tasks_by_slack_task_ref_id: dict[EntityId, InboxTask],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        found_task = all_inbox_tasks_by_slack_task_ref_id.get(
            slack_task.ref_id,
            None,
        )

        if found_task:
            if (
                not gen_even_if_not_modified
                and found_task.last_modified_time >= slack_task.last_modified_time
            ):
                return gen_log_entry

            found_task = found_task.update_link_to_slack_task(
                ctx,
                user=slack_task.user,
                channel=slack_task.channel,
                message=slack_task.message,
                generation_extra_info=slack_task.generation_extra_info,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_slack_task(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                slack_task_ref_id=slack_task.ref_id,
                user=slack_task.user,
                channel=slack_task.channel,
                generation_extra_info=slack_task.generation_extra_info,
                message=slack_task.message,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                slack_task = slack_task.mark_as_used_for_generation(ctx)
                await uow.get_for(SlackTask).save(slack_task)
                await progress_reporter.mark_updated(slack_task)

                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _generate_email_inbox_task_for_email_task(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        email_task: EmailTask,
        inbox_task_collection: InboxTaskCollection,
        all_inbox_tasks_by_email_task_ref_id: dict[EntityId, InboxTask],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        found_task = all_inbox_tasks_by_email_task_ref_id.get(
            email_task.ref_id,
            None,
        )

        if found_task:
            if (
                not gen_even_if_not_modified
                and found_task.last_modified_time >= email_task.last_modified_time
            ):
                return gen_log_entry

            found_task = found_task.update_link_to_email_task(
                ctx,
                from_address=email_task.from_address,
                from_name=email_task.from_name,
                to_address=email_task.to_address,
                subject=email_task.subject,
                body=email_task.body,
                generation_extra_info=email_task.generation_extra_info,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                await uow.get_for(InboxTask).save(found_task)

            gen_log_entry = gen_log_entry.add_entity_updated(
                ctx,
                found_task,
            )
        else:
            inbox_task = InboxTask.new_inbox_task_for_email_task(
                ctx,
                inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                email_task_ref_id=email_task.ref_id,
                from_address=email_task.from_address,
                from_name=email_task.from_name,
                to_address=email_task.to_address,
                subject=email_task.subject,
                body=email_task.body,
                generation_extra_info=email_task.generation_extra_info,
            )

            async with self._domain_storage_engine.get_unit_of_work() as uow:
                email_task = email_task.mark_as_used_for_generation(ctx)
                await uow.get_for(EmailTask).save(email_task)
                await progress_reporter.mark_updated(email_task)

                inbox_task = await uow.get_for(InboxTask).create(inbox_task)

            gen_log_entry = gen_log_entry.add_entity_created(
                ctx,
                inbox_task,
            )

        return gen_log_entry

    async def _generate_eval_tasks_for_life_plan(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        inbox_task_collection: InboxTaskCollection,
        today: ADate,
        period_filter: frozenset[RecurringTaskPeriod] | None,
        life_plan: LifePlan,
        all_eval_tasks_by_timeline: dict[str, InboxTask],
        gen_even_if_not_modified: bool,
        gen_log_entry: GenLogEntry,
    ) -> GenLogEntry:
        if life_plan.eval_approach.should_do_nothing:
            return gen_log_entry

        # An eval approach other than none makes tasks, with their parameters.
        gen_params = cast(RecurringTaskGenParams, life_plan.eval_task_gen_params)

        for period in life_plan.eval_periods:
            if period_filter is not None and period not in period_filter:
                continue

            real_today = today.add_days(
                life_plan.eval_task_generation_in_advance_days.get(period, 0)
            )

            schedule = schedules.get_schedule(
                period,
                EntityName(f"Evaluate {period.value} life plan for"),
                real_today.to_timestamp_at_end_of_day(),
            )

            found_eval_task = all_eval_tasks_by_timeline.get(schedule.timeline, None)

            if found_eval_task:
                if (
                    not gen_even_if_not_modified
                    and found_eval_task.last_modified_time
                    >= life_plan.last_modified_time
                ):
                    continue

                found_eval_task = found_eval_task.update_link_to_life_plan_eval(
                    ctx,
                    eisen=gen_params.eisen,
                    difficulty=gen_params.difficulty,
                    due_date=schedule.due_date,
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    await uow.get_for(InboxTask).save(found_eval_task)
                gen_log_entry = gen_log_entry.add_entity_updated(
                    ctx,
                    found_eval_task,
                )
            else:
                inbox_task = InboxTask.new_inbox_task_for_life_plan_eval(
                    ctx,
                    inbox_task_collection_ref_id=inbox_task_collection.ref_id,
                    name=schedule.full_name,
                    eisen=gen_params.eisen,
                    difficulty=gen_params.difficulty,
                    actionable_date=schedule.due_date.add_days(
                        -life_plan.eval_task_generation_in_advance_days.get(period, 0)
                    ),
                    due_date=schedule.due_date,
                    life_plan_ref_id=life_plan.ref_id,
                    recurring_task_timeline=schedule.timeline,
                    recurring_task_gen_right_now=real_today.to_timestamp_at_end_of_day(),
                )

                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    inbox_task = await uow.get_for(InboxTask).create(inbox_task)
                gen_log_entry = gen_log_entry.add_entity_created(
                    ctx,
                    inbox_task,
                )

        return gen_log_entry


class _Relink(typing.Protocol):
    """How an owner's task is made again from it: its `update_link_to_...`."""

    def __call__(
        self,
        inbox_task: InboxTask,
        ctx: DomainContext,
        name: InboxTaskName,
        recurring_timeline: str,
        eisen: Eisen,
        difficulty: Difficulty,
        actionable_date: ADate | None,
        due_time: ADate,
        /,
    ) -> InboxTask:
        """Make the task again."""
        ...


def _timeline_of(inbox_task: InboxTask) -> str:
    """The timeline of a generated inbox task, which every generated one has."""
    if inbox_task.recurring_timeline is None:
        raise Exception(
            f"Expected that inbox task with id='{inbox_task.ref_id}' has a recurring timeline"
        )
    return inbox_task.recurring_timeline

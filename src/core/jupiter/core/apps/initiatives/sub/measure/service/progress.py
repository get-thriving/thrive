"""Working out how the outcomes and efforts of initiatives are going."""

from collections import defaultdict
from dataclasses import dataclass, field
from typing import assert_never

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.stats import BigPlanStats
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.chores.root import Chore
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriod,
    HabitStreakInactivePeriodRepository,
)
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.progress.big_plan import (
    BigPlanStanding,
    big_plan_progress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.due_task import DueTask
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.metric import (
    MetricReading,
    metric_progress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.moment import InitiativeMoment
from jupiter.core.apps.initiatives.sub.measure.progress.share import share_progress
from jupiter.core.apps.initiatives.sub.measure.progress.smart_list import (
    SmartListEntry,
    smart_list_progress,
)
from jupiter.core.apps.initiatives.sub.measure.progress.times import times_progress
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.load_subjects import (
    InitiativeSubject,
    LoadInitiativeSubjectsService,
)
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.common.sub.inbox_tasks.outcome import InboxTaskOutcome
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


@dataclass
class _Facts:
    """What there is about the subjects, by the subject."""

    entries: dict[EntityId, list[MetricEntry]] = field(
        default_factory=lambda: defaultdict(list)
    )
    items: dict[EntityId, list[SmartListItem]] = field(
        default_factory=lambda: defaultdict(list)
    )
    stats: dict[EntityId, BigPlanStats] = field(default_factory=dict)
    inactive_periods: dict[EntityId, list[HabitStreakInactivePeriod]] = field(
        default_factory=lambda: defaultdict(list)
    )
    outcomes: dict[EntityLink, list[InboxTaskOutcome]] = field(
        default_factory=lambda: defaultdict(list)
    )


class InitiativeProgressService:
    """Work out how the outcomes and efforts of initiatives are going.

    It is all worked out from what the subjects have when it is asked for. However
    many measures there are, it makes the same few queries. See RFC 0002.
    """

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        now: Timestamp,
        initiatives: list[Initiative],
        measures: list[InitiativeMeasure],
    ) -> dict[EntityId, list[InitiativeMeasureEntry]]:
        """Work it out for a user, by initiative, in the order they were added."""
        subjects = await LoadInitiativeSubjectsService().do_it(
            uow, user.ref_id, measures
        )
        facts = await self._load_facts(uow, initiatives, subjects)
        moments = {it.ref_id: InitiativeMoment.of(it, user, now) for it in initiatives}

        entries: dict[EntityId, list[InitiativeMeasureEntry]] = {
            it.ref_id: [] for it in initiatives
        }
        for measure in sorted(measures, key=lambda m: m.ref_id.as_int()):
            subject = subjects.get(measure.subject)
            entries[measure.initiative.ref_id].append(
                InitiativeMeasureEntry(
                    measure=measure,
                    metric=subject if isinstance(subject, Metric) else None,
                    smart_list=subject if isinstance(subject, SmartList) else None,
                    big_plan=subject if isinstance(subject, BigPlan) else None,
                    habit=subject if isinstance(subject, Habit) else None,
                    chore=subject if isinstance(subject, Chore) else None,
                    progress=(
                        self._progress(
                            user,
                            moments[measure.initiative.ref_id],
                            measure,
                            subject,
                            facts,
                        )
                        if subject is not None
                        else None
                    ),
                )
            )
        return entries

    async def _load_facts(
        self,
        uow: DomainUnitOfWork,
        initiatives: list[Initiative],
        subjects: dict[EntityLink, InitiativeSubject],
    ) -> _Facts:
        facts = _Facts()

        metrics = {s.ref_id: s for s in subjects.values() if isinstance(s, Metric)}
        if metrics:
            for entry in await uow.get_for(MetricEntry).find_all_generic(
                allow_archived=True, metric_ref_id=list(metrics)
            ):
                if self._was_kept(entry, metrics[entry.metric.ref_id]):
                    facts.entries[entry.metric.ref_id].append(entry)

        smart_lists = {
            s.ref_id: s for s in subjects.values() if isinstance(s, SmartList)
        }
        if smart_lists:
            for item in await uow.get_for(SmartListItem).find_all_generic(
                allow_archived=True, smart_list_ref_id=list(smart_lists)
            ):
                if self._was_kept(item, smart_lists[item.smart_list.ref_id]):
                    facts.items[item.smart_list.ref_id].append(item)

        big_plan_ref_ids = [
            s.ref_id for s in subjects.values() if isinstance(s, BigPlan)
        ]
        if big_plan_ref_ids:
            facts.stats = {
                stats.big_plan.ref_id: stats
                for stats in await uow.get_for_record(BigPlanStats).find_all(
                    big_plan_ref_ids
                )
            }

        recurring = [
            link for link, s in subjects.items() if isinstance(s, Habit | Chore)
        ]
        if recurring:
            start = min(it.start_date.first_day for it in initiatives)
            end = max(it.end_date.last_day for it in initiatives)
            # A task can be done ahead of time, but is due in a year at the latest.
            for outcome in await uow.get(InboxTaskRepository).find_outcomes_for_owners(
                recurring, start, end.add_years(1)
            ):
                facts.outcomes[outcome.owner].append(outcome)
            for period in await uow.get(
                HabitStreakInactivePeriodRepository
            ).find_all_for_habits_overlapping(
                [s.ref_id for s in subjects.values() if isinstance(s, Habit)],
                start,
                end,
            ):
                facts.inactive_periods[period.habit.ref_id].append(period)

        return facts

    @staticmethod
    def _was_kept(part: MetricEntry | SmartListItem, whole: Metric | SmartList) -> bool:
        """Whether a part was not archived, or only along with the whole of it.

        Archiving the whole does it to all its parts at the same time. Archiving
        just a part takes it back.
        """
        return part.archived_time == whole.archived_time

    def _progress(
        self,
        user: User,
        moment: InitiativeMoment,
        measure: InitiativeMeasure,
        subject: InitiativeSubject,
        facts: _Facts,
    ) -> InitiativeMeasureProgress:
        match measure.target:
            case InitiativeMetricTarget() as target:
                return metric_progress(
                    target,
                    moment,
                    [
                        MetricReading(entry.collection_time, entry.value)
                        for entry in sorted(
                            facts.entries[subject.ref_id],
                            key=lambda e: (e.collection_time, e.ref_id.as_int()),
                        )
                    ],
                )
            case InitiativeSmartListTarget() as target:
                return smart_list_progress(
                    target,
                    moment,
                    [
                        SmartListEntry(
                            added_on=user.local_date(item.created_time),
                            done_on=(
                                user.local_date(item.completed_time)
                                if item.completed_time is not None
                                and moment.counts(item.completed_time)
                                else None
                            ),
                        )
                        for item in facts.items[subject.ref_id]
                        if moment.counts(item.created_time)
                    ],
                )
            case InitiativeBigPlanTarget() as target:
                assert isinstance(subject, BigPlan)  # the only one with this target
                return big_plan_progress(
                    target, moment, self._standing(user, moment, subject, facts)
                )
            case InitiativeShareTarget() as target:
                return share_progress(
                    target,
                    moment,
                    (
                        [
                            task
                            for task in self._due_tasks(user, moment, measure, facts)
                            if not any(
                                period.start_date <= task.due_on <= period.end_date
                                for period in facts.inactive_periods[subject.ref_id]
                            )
                        ]
                        if isinstance(subject, Habit)
                        else self._due_tasks(user, moment, measure, facts)
                    ),
                )
            case InitiativeTimesTarget() as target:
                return times_progress(
                    target, moment, self._due_tasks(user, moment, measure, facts)
                )
            case _:
                assert_never(measure.target)

    def _standing(
        self, user: User, moment: InitiativeMoment, big_plan: BigPlan, facts: _Facts
    ) -> BigPlanStanding:
        stats = facts.stats.get(big_plan.ref_id)
        return BigPlanStanding(
            status=big_plan.status,
            done_on=(
                user.local_date(big_plan.completed_time)
                if big_plan.status is BigPlanStatus.DONE
                and big_plan.completed_time is not None
                and moment.counts(big_plan.completed_time)
                else None
            ),
            due_on=big_plan.due_date,
            tasks_cnt=stats.all_inbox_tasks_cnt if stats else 0,
            done_tasks_cnt=stats.completed_inbox_tasks_cnt if stats else 0,
        )

    def _due_tasks(
        self,
        user: User,
        moment: InitiativeMoment,
        measure: InitiativeMeasure,
        facts: _Facts,
    ) -> list[DueTask]:
        return [
            DueTask(
                due_on=outcome.due_date,
                done_on=(
                    user.local_date(outcome.done_time)
                    if outcome.done_time is not None
                    and moment.counts(outcome.done_time)
                    else None
                ),
            )
            for outcome in facts.outcomes[measure.subject]
        ]

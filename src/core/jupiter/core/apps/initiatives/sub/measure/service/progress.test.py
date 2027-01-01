"""Tests for working out how the outcomes and efforts of initiatives are going."""

from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    big_plan_link,
    put_in_status,
)
from jupiter.core.apps.chores.testing.builders import a_chore, chore_link
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    an_inactive_period,
    habit_link,
)
from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.measure_entry import (
    InitiativeMeasureEntry,
)
from jupiter.core.apps.initiatives.sub.measure.progress.measure_progress import (
    InitiativeMeasureProgress,
)
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.apps.initiatives.sub.measure.service.progress import (
    InitiativeProgressService,
)
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.metric import (
    InitiativeMetricTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.share import InitiativeShareTarget
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.core.apps.initiatives.sub.measure.target.smart_list import (
    InitiativeSmartListTarget,
)
from jupiter.core.apps.initiatives.sub.measure.target.times import InitiativeTimesTarget
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    change_initiative,
)
from jupiter.core.apps.initiatives.testing.measures import (
    a_measure,
    checkpoints,
    how_checkpoints_went,
)
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.use_case.archive import (
    MetricEntryArchiveArgs,
    MetricEntryArchiveUseCase,
)
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry, metric_link
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.core.apps.smart_lists.sub.item.use_case.archive import (
    SmartListItemArchiveArgs,
    SmartListItemArchiveUseCase,
)
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    store_chore_task,
    store_habit_task,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.update_action import UpdateAction

_HALF_BY_THE_END = checkpoints((50, None))
_AT_LEAST_HALF = InitiativeMetricTarget.new(
    InitiativeTargetSide.AT_LEAST, _HALF_BY_THE_END
)


async def _in_2026(world: World) -> Initiative:
    """An initiative for the year, which the tests are in the middle of."""
    return await an_initiative(
        world, start_date=InitiativeDate("2026-Q1"), end_date=InitiativeDate("2026-12")
    )


def _at(month: int, day: int, hour: int = 9) -> Timestamp:
    return Timestamp.from_components(2026, month, day, hour, 0)


async def _entries(
    world: World,
    *initiatives: Initiative,
    as_user: EntityId | None = None,
    at: Timestamp | None = None,
) -> list[InitiativeMeasureEntry]:
    async with world.uow() as uow:
        measures = await uow.get_for(InitiativeMeasure).find_all_generic(
            initiative_ref_id=[it.ref_id for it in initiatives]
        )
        user = await world.user()
        if as_user is not None:
            user = await uow.get_for(type(user)).load_by_id(as_user)
        entries = await InitiativeProgressService().do_it(
            uow,
            user,
            at or world.time.get_current_time(),
            list(initiatives),
            measures,
        )
    return [entry for it in initiatives for entry in entries[it.ref_id]]


async def _progress(
    world: World, initiative: Initiative, at: Timestamp | None = None
) -> InitiativeMeasureProgress:
    (entry,) = await _entries(world, initiative, at=at)
    assert entry.progress is not None
    return entry.progress


async def _make_done(world: World, item: SmartListItem, at: Timestamp) -> None:
    async with world.uow() as uow:
        await uow.get_for(SmartListItem).save(
            item.update(
                make_domain_context(at),
                name=UpdateAction.do_nothing(),
                is_done=UpdateAction.change_to(True),
                url=UpdateAction.do_nothing(),
            )
        )


async def test_there_is_nothing_without_measures(world: World) -> None:
    """Nor without initiatives."""
    assert await _entries(world, await _in_2026(world)) == []
    assert await _entries(world) == []


async def test_a_metric_goes_by_its_entries(world: World) -> None:
    """In the order of their days, and the latest made for the same day."""
    initiative, metric = await _in_2026(world), await a_metric(world)
    await an_entry(world, metric.ref_id, 30, "2026-06-10")
    await an_entry(world, metric.ref_id, 0, "2025-12-31")
    await an_entry(world, metric.ref_id, 40, "2026-06-10")
    await a_measure(world, initiative, metric_link(metric), _AT_LEAST_HALF)

    (entry,) = await _entries(world, initiative)

    assert entry.metric == metric
    assert entry.progress is not None
    assert (entry.progress.current, entry.progress.percent) == (40, 80)
    assert entry.progress.state.value == "on-track"


async def _archive_metric(world: World, metric: Metric) -> None:
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))


async def test_an_entry_archived_on_its_own_never_counts(world: World) -> None:
    """Archiving one entry takes it back, archiving the metric keeps its history."""
    initiative, metric = await _in_2026(world), await a_metric(world)
    await an_entry(world, metric.ref_id, 10, "2026-01-01")
    wrong = await an_entry(world, metric.ref_id, 99, "2026-06-10")
    await world.execute(
        MetricEntryArchiveUseCase, MetricEntryArchiveArgs(ref_id=wrong.ref_id)
    )
    await a_measure(world, initiative, metric_link(metric), _AT_LEAST_HALF)

    assert (await _progress(world, initiative)).current == 10
    world.time.set(_at(6, 16))
    await _archive_metric(world, metric)
    assert (await _progress(world, initiative)).current == 10


async def test_a_smart_list_goes_by_when_its_items_were_done(world: World) -> None:
    """Without an item archived on its own, also once the list is archived."""
    initiative, smart_list = await _in_2026(world), await a_smart_list(world)
    dune = await a_smart_list_item(world, smart_list.ref_id, "Dune")
    emma = await a_smart_list_item(world, smart_list.ref_id, "Emma")
    await a_smart_list_item(world, smart_list.ref_id, "Ulysses")
    await _make_done(world, dune, _at(6, 15))
    await world.execute(
        SmartListItemArchiveUseCase, SmartListItemArchiveArgs(ref_id=emma.ref_id)
    )
    await a_measure(
        world,
        initiative,
        smart_list_link(smart_list),
        InitiativeSmartListTarget.new(checkpoints((90, None))),
    )

    (entry,) = await _entries(world, initiative)
    assert entry.smart_list == smart_list
    assert entry.progress is not None
    assert entry.progress.current == 50

    world.time.set(_at(6, 16))
    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=smart_list.ref_id)
    )
    assert (await _progress(world, initiative)).current == 50


async def test_a_big_plan_goes_by_its_status(world: World) -> None:
    """Done in the initiative it is reached."""
    initiative, big_plan = await _in_2026(world), await a_big_plan(world)
    await a_measure(
        world, initiative, big_plan_link(big_plan), InitiativeBigPlanTarget.new(None)
    )

    before = await _progress(world, initiative)
    done = await put_in_status(world, big_plan, BigPlanStatus.DONE)
    (entry,) = await _entries(world, initiative)

    assert (before.state.value, before.percent) == ("not-started", 0)
    assert entry.big_plan == done
    assert entry.progress is not None
    assert (entry.progress.state.value, entry.progress.percent) == ("reached", 100)


async def test_a_habit_goes_by_its_tasks(world: World) -> None:
    """Without the ones due while it did not count."""
    initiative, habit = await _in_2026(world), await a_habit(world)
    for due, done_at in [
        ("2026-05-04", _at(5, 4)),
        ("2026-05-11", _at(5, 11)),
        ("2026-05-18", None),
        ("2026-05-25", None),
        ("2025-12-29", None),  # before the start
    ]:
        await store_habit_task(
            world, habit.ref_id, at=_at(5, 1), completed_at=done_at, due=due
        )
    await a_measure(
        world,
        initiative,
        habit_link(habit),
        InitiativeShareTarget.new(_HALF_BY_THE_END),
    )

    assert (await _progress(world, initiative)).current == 50
    await an_inactive_period(
        world, habit, ADate.from_str("2026-05-25"), ADate.from_str("2026-05-26")
    )
    (entry,) = await _entries(world, initiative)
    assert entry.habit is not None
    assert entry.habit.ref_id == habit.ref_id
    assert entry.progress is not None
    assert entry.progress.current == 67


async def test_a_chore_goes_by_its_tasks(world: World) -> None:
    """How many times as well as how often."""
    often, times = await _in_2026(world), await _in_2026(world)
    chore = await a_chore(world)
    await store_chore_task(
        world, chore.ref_id, at=_at(5, 1), completed_at=_at(5, 5), due="2026-05-04"
    )
    await store_chore_task(world, chore.ref_id, at=_at(5, 1), due="2026-05-11")
    await a_measure(
        world, often, chore_link(chore), InitiativeShareTarget.new(_HALF_BY_THE_END)
    )
    await a_measure(
        world,
        times,
        chore_link(chore),
        InitiativeTimesTarget.new(checkpoints((4, None))),
    )

    first, second = await _entries(world, often, times)

    assert first.chore == second.chore == chore
    assert first.progress is not None
    assert second.progress is not None
    assert first.progress.current == 50
    assert (second.progress.current, second.progress.percent) == (1, 25)


async def test_what_was_done_after_it_was_finished_does_not_count(world: World) -> None:
    """Not even on the same day."""
    initiative = await _in_2026(world)
    smart_list, big_plan = await a_smart_list(world), await a_big_plan(world)
    chore = await a_chore(world)
    dune = await a_smart_list_item(world, smart_list.ref_id, "Dune")
    await a_measure(
        world,
        initiative,
        smart_list_link(smart_list),
        InitiativeSmartListTarget.new(_HALF_BY_THE_END),
    )
    await a_measure(
        world, initiative, big_plan_link(big_plan), InitiativeBigPlanTarget.new(None)
    )
    await a_measure(
        world,
        initiative,
        chore_link(chore),
        InitiativeTimesTarget.new(checkpoints((1, None))),
    )
    initiative = await change_initiative(
        world, initiative, status=InitiativeStatus.FINISHED
    )

    world.time.set(_at(6, 15, 12))
    await _make_done(world, dune, _at(6, 15, 12))
    await a_smart_list_item(world, smart_list.ref_id, "Emma")
    await put_in_status(world, big_plan, BigPlanStatus.DONE)
    await store_chore_task(
        world,
        chore.ref_id,
        at=_at(6, 14),
        completed_at=_at(6, 15, 12),
        due="2026-06-15",
    )

    entries = await _entries(world, initiative)
    assert [e.progress.state.value for e in entries if e.progress] == ["missed"] * 3
    assert entries[0].progress is not None
    assert how_checkpoints_went(entries[0].progress) == [("missed", 0)]


async def test_what_a_user_cannot_see_has_no_progress(world: World) -> None:
    """Nor does it say what it is, until it is shared with them."""
    bob = await another_user(world)
    initiative, metric = await _in_2026(world), await a_metric(world)
    await an_entry(world, metric.ref_id, 84)
    measure = await a_measure(world, initiative, metric_link(metric), _AT_LEAST_HALF)

    (hidden,) = await _entries(world, initiative, as_user=bob)
    await invite(world, metric_link(metric), bob)
    (shown,) = await _entries(world, initiative, as_user=bob)

    assert (hidden.measure, hidden.metric, hidden.progress) == (measure, None, None)
    assert shown.metric == metric
    assert shown.progress is not None


async def test_measures_come_in_the_order_they_were_added(world: World) -> None:
    """Each under its own initiative."""
    one, other = await _in_2026(world), await _in_2026(world)
    metrics = [await a_metric(world, name) for name in ("Weight", "Steps", "Sleep")]
    for initiative, metric in (
        (one, metrics[2]),
        (other, metrics[1]),
        (one, metrics[0]),
    ):
        await a_measure(world, initiative, metric_link(metric), _AT_LEAST_HALF)

    entries = await _entries(world, other, one)

    assert [str(e.metric.name) for e in entries if e.metric] == [
        "Steps",
        "Sleep",
        "Weight",
    ]

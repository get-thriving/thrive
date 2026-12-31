"""What the habit streak repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriod,
    HabitStreakInactivePeriodRepository,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.use_case.archive import (
    HabitStreakInactivePeriodArchiveArgs,
    HabitStreakInactivePeriodArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit, an_inactive_period
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)

# Before the week the habits are made in, so that the marks their tasks leave
# behind do not get in the way.
_DAYS = ("2026-05-01", "2026-05-02", "2026-05-03", "2026-05-04")


def _day(day: str) -> ADate:
    return ADate.from_str(day)


def _mark(
    world: World,
    habit: Habit,
    day: str,
    status: InboxTaskStatus = InboxTaskStatus.NOT_STARTED,
) -> HabitStreakMark:
    return HabitStreakMark.new_mark(
        world.domain_context(),
        habit_ref_id=habit.ref_id,
        date=_day(day),
        statuses={EntityId("100"): status},
    )


def _seen(marks: list[HabitStreakMark]) -> list[tuple[EntityId, str]]:
    return sorted((mark.habit.ref_id, str(mark.date)) for mark in marks)


async def _created(world: World, *marks: HabitStreakMark) -> None:
    async with world.uow() as uow:
        for mark in marks:
            await uow.get(HabitStreakMarkRepository).create(mark)


async def _loaded(world: World, habit: Habit, day: str) -> HabitStreakMark | None:
    async with world.uow() as uow:
        return await uow.get(HabitStreakMarkRepository).load_by_key_optional(
            (habit.ref_id, _day(day))
        )


async def repositories_are(world: World, marks: type, periods: type) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(HabitStreakMarkRepository), marks)
        assert isinstance(uow.get_for(HabitStreakInactivePeriod), periods)


async def a_mark_is_made_once_per_day(world: World) -> None:
    """A second mark for the same habit and day clashes."""
    habit = await a_habit(world)
    await _created(world, _mark(world, habit, _DAYS[0]))

    with pytest.raises(RecordAlreadyExistsError):
        await _created(world, _mark(world, habit, _DAYS[0]))


async def a_mark_is_saved_loaded_and_removed(world: World) -> None:
    """By the habit and the day."""
    habit = await a_habit(world)
    await _created(world, _mark(world, habit, _DAYS[0]))

    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).save(
            _mark(world, habit, _DAYS[0], InboxTaskStatus.DONE)
        )
    loaded = await _loaded(world, habit, _DAYS[0])
    assert loaded is not None
    assert loaded.statuses == {EntityId("100"): InboxTaskStatus.DONE}
    assert await _loaded(world, habit, _DAYS[1]) is None

    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).remove((habit.ref_id, _day(_DAYS[0])))
    assert await _loaded(world, habit, _DAYS[0]) is None


async def a_missing_mark_is_not_saved_or_removed(world: World) -> None:
    """There is nothing to change."""
    habit = await a_habit(world)

    with pytest.raises(RecordNotFoundError):
        async with world.uow() as uow:
            await uow.get(HabitStreakMarkRepository).save(_mark(world, habit, _DAYS[0]))
    with pytest.raises(RecordNotFoundError):
        async with world.uow() as uow:
            await uow.get(HabitStreakMarkRepository).remove(
                (habit.ref_id, _day(_DAYS[0]))
            )


async def marks_are_found_for_one_habit_or_several(world: World) -> None:
    """By the habit, the habits, or the days between two dates, both counted."""
    reading = await a_habit(world, "Read a book")
    running = await a_habit(world, "Go for a run")
    await _created(
        world,
        *(_mark(world, reading, day) for day in _DAYS),
        _mark(world, running, _DAYS[1]),
    )

    async with world.uow() as uow:
        repository = uow.get(HabitStreakMarkRepository)
        between = await repository.find_all_between_dates(
            reading.ref_id, _day(_DAYS[1]), _day(_DAYS[2])
        )
        for_both = await repository.find_all_for_habits_between_dates(
            [reading.ref_id, running.ref_id], _day(_DAYS[0]), _day(_DAYS[1])
        )
        for_none = await repository.find_all_for_habits_between_dates(
            [], _day(_DAYS[0]), _day(_DAYS[3])
        )
        all_of_running = await repository.find_all(running.ref_id)
        all_of_both = await repository.find_all([reading.ref_id, running.ref_id])

    assert _seen(between) == [(reading.ref_id, _DAYS[1]), (reading.ref_id, _DAYS[2])]
    assert _seen(for_both) == sorted(
        [
            (reading.ref_id, _DAYS[0]),
            (reading.ref_id, _DAYS[1]),
            (running.ref_id, _DAYS[1]),
        ]
    )
    assert for_none == []
    assert (running.ref_id, _DAYS[1]) in _seen(all_of_running)
    assert {ref_id for ref_id, _ in _seen(all_of_running)} == {running.ref_id}
    assert {ref_id for ref_id, _ in _seen(all_of_both)} == {
        reading.ref_id,
        running.ref_id,
    }


async def upsert_makes_a_mark_then_changes_it(world: World) -> None:
    """One at a time."""
    habit = await a_habit(world)

    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).upsert(_mark(world, habit, _DAYS[0]))
    async with world.uow() as uow:
        await uow.get(HabitStreakMarkRepository).upsert(
            _mark(world, habit, _DAYS[0], InboxTaskStatus.DONE)
        )

    loaded = await _loaded(world, habit, _DAYS[0])
    assert loaded is not None
    assert loaded.statuses == {EntityId("100"): InboxTaskStatus.DONE}


async def upsert_all_makes_and_changes_marks_at_once(world: World) -> None:
    """New days are made, known ones take the new statuses, none is a no-op."""
    habit = await a_habit(world)
    await _created(world, _mark(world, habit, _DAYS[0]))

    async with world.uow() as uow:
        repository = uow.get(HabitStreakMarkRepository)
        await repository.upsert_all([])
        await repository.upsert_all(
            [
                _mark(world, habit, _DAYS[0], InboxTaskStatus.DONE),
                _mark(world, habit, _DAYS[1], InboxTaskStatus.DONE),
            ]
        )

    for day in _DAYS[:2]:
        loaded = await _loaded(world, habit, day)
        assert loaded is not None
        assert loaded.statuses == {EntityId("100"): InboxTaskStatus.DONE}


async def inactive_periods_are_found_when_they_overlap(world: World) -> None:
    """Touching an end counts, archived ones only when asked for."""
    reading = await a_habit(world, "Read a book")
    running = await a_habit(world, "Go for a run")
    early = await an_inactive_period(
        world, reading, _day("2026-04-01"), _day("2026-04-10"), "Early"
    )
    late = await an_inactive_period(
        world, reading, _day("2026-04-20"), _day("2026-04-30"), "Late"
    )
    gone = await an_inactive_period(
        world, reading, _day("2026-04-12"), _day("2026-04-14"), "Gone"
    )
    other = await an_inactive_period(
        world, running, _day("2026-04-15"), _day("2026-04-15"), "Other"
    )
    await world.execute(
        HabitStreakInactivePeriodArchiveUseCase,
        HabitStreakInactivePeriodArchiveArgs(ref_id=gone.ref_id),
    )

    async with world.uow() as uow:
        repository = uow.get(HabitStreakInactivePeriodRepository)
        touching = await repository.find_all_for_habit_overlapping(
            reading.ref_id, _day("2026-04-10"), _day("2026-04-20")
        )
        with_archived = await repository.find_all_for_habit_overlapping(
            reading.ref_id,
            _day("2026-04-10"),
            _day("2026-04-20"),
            allow_archived=True,
        )
        in_between = await repository.find_all_for_habit_overlapping(
            reading.ref_id, _day("2026-04-15"), _day("2026-04-19")
        )
        for_both = await repository.find_all_for_habits_overlapping(
            [reading.ref_id, running.ref_id], _day("2026-04-11"), _day("2026-04-20")
        )
        for_both_with_archived = await repository.find_all_for_habits_overlapping(
            [reading.ref_id, running.ref_id],
            _day("2026-04-11"),
            _day("2026-04-20"),
            allow_archived=True,
        )
        for_none = await repository.find_all_for_habits_overlapping(
            [], _day("2026-04-01"), _day("2026-04-30")
        )

    def ids(periods: list[HabitStreakInactivePeriod]) -> set[EntityId]:
        return {period.ref_id for period in periods}

    assert ids(touching) == {early.ref_id, late.ref_id}
    assert ids(with_archived) == {early.ref_id, late.ref_id, gone.ref_id}
    assert in_between == []
    assert ids(for_both) == {late.ref_id, other.ref_id}
    assert ids(for_both_with_archived) == {late.ref_id, other.ref_id, gone.ref_id}
    assert for_none == []


async def dates_are_found_where_a_habit_is_active(world: World) -> None:
    """Each once, between two dates, for the habits asked about."""
    run, read, other = (
        await a_habit(world, "Run"),
        await a_habit(world, "Read"),
        await a_habit(world, "Write"),
    )
    await _created(
        world,
        *(_mark(world, run, day) for day in _DAYS),
        _mark(world, read, _DAYS[2]),
        _mark(world, other, "2026-05-05"),
    )
    await an_inactive_period(world, run, _day(_DAYS[1]), _day(_DAYS[2]))
    called_off = await an_inactive_period(world, run, _day(_DAYS[3]), _day(_DAYS[3]))
    await world.execute(
        HabitStreakInactivePeriodArchiveUseCase,
        HabitStreakInactivePeriodArchiveArgs(ref_id=called_off.ref_id),
    )

    async def dates(habits: list[Habit], start: str = _DAYS[0]) -> list[str]:
        async with world.uow() as uow:
            found = await uow.get(
                HabitStreakMarkRepository
            ).find_active_dates_for_habits(
                [habit.ref_id for habit in habits], _day(start), _day("2026-05-10")
            )
        return [str(date) for date in found]

    assert await dates([]) == []
    assert await dates([run]) == [_DAYS[0], _DAYS[3]]
    assert await dates([run, read]) == [_DAYS[0], _DAYS[2], _DAYS[3]]
    assert await dates([run, read], start=_DAYS[1]) == [_DAYS[2], _DAYS[3]]

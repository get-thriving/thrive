"""What the gamification repositories do, on each backend. See ADR 0027."""

import dataclasses

import pytest
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.gamification.score_log import ScoreLog, ScoreLogRepository
from jupiter.core.gamification.score_log_entry import (
    ScoreLogEntry,
    ScoreLogEntryRepository,
)
from jupiter.core.gamification.score_period_best import (
    ScorePeriodBest,
    ScorePeriodBestRepository,
)
from jupiter.core.gamification.score_stats import ScoreStats, ScoreStatsRepository
from jupiter.core.gamification.streak_day import StreakDay, StreakDayRepository
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_stats import (
    StreakStats,
    StreakStatsRepository,
)
from jupiter.core.gamification.testing.builders import june_run, score_log_of
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)

_DAILY = RecurringTaskPeriod.DAILY
_WEEKLY = RecurringTaskPeriod.WEEKLY
_YEARLY = RecurringTaskPeriod.YEARLY


async def repositories_are(
    world: World,
    logs: type,
    entries: type,
    stats: type,
    bests: type,
    streak_days: type,
    streak_stats: type,
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(ScoreLogRepository), logs)
        assert isinstance(uow.get_for(ScoreLog), logs)
        assert isinstance(uow.get(ScoreLogEntryRepository), entries)
        assert isinstance(uow.get_for(ScoreLogEntry), entries)
        assert isinstance(uow.get(ScoreStatsRepository), stats)
        assert isinstance(uow.get(ScorePeriodBestRepository), bests)
        assert isinstance(uow.get(StreakDayRepository), streak_days)
        assert isinstance(uow.get(StreakStatsRepository), streak_stats)


def _stats(
    world: World,
    log_ref_id: EntityId,
    period: RecurringTaskPeriod | None,
    timeline: str,
    total: int = 0,
) -> ScoreStats:
    return dataclasses.replace(
        ScoreStats.new_score_stats(
            world.domain_context(), log_ref_id, period, timeline
        ),
        total_score=total,
    )


def _best(
    world: World,
    log_ref_id: EntityId,
    period: RecurringTaskPeriod | None,
    timeline: str,
    sub_period: RecurringTaskPeriod,
    total: int = 0,
) -> ScorePeriodBest:
    return dataclasses.replace(
        ScorePeriodBest.new_score_period_best(
            world.domain_context(), log_ref_id, period, timeline, sub_period
        ),
        total_score=total,
    )


async def stats_are_kept_by_their_key(world: World) -> None:
    """Made once, saved, removed; the lifetime ones too."""
    log = await score_log_of(world)
    for period in (_DAILY, None):
        stats = _stats(world, log.ref_id, period, "t1", 3)
        async with world.uow() as uow:
            await uow.get(ScoreStatsRepository).create(stats)
        # A refused insert spoils the rest of a Postgres transaction.
        with pytest.raises(RecordAlreadyExistsError):
            async with world.uow() as uow:
                await uow.get(ScoreStatsRepository).create(stats)
        async with world.uow() as uow:
            repo = uow.get(ScoreStatsRepository)
            assert await repo.load_by_key_optional(stats.key) == stats
            await repo.save(dataclasses.replace(stats, total_score=7))
            loaded = await repo.load_by_key_optional(stats.key)
            assert loaded is not None
            assert loaded.total_score == 7
            assert loaded.period == period
            await repo.remove(stats.key)
            assert await repo.load_by_key_optional(stats.key) is None
            with pytest.raises(RecordNotFoundError):
                await repo.remove(stats.key)
            with pytest.raises(RecordNotFoundError):
                await repo.save(stats)


async def stats_are_found_by_log(world: World) -> None:
    """For one log or several, and not for another's."""
    bob_log = await score_log_of(world, await another_user(world, "Bob"))
    log = await score_log_of(world)
    async with world.uow() as uow:
        repo = uow.get(ScoreStatsRepository)
        await repo.create(_stats(world, log.ref_id, _DAILY, "t1"))
        await repo.create(_stats(world, log.ref_id, None, "Lifetime"))
        await repo.create(_stats(world, bob_log.ref_id, _DAILY, "t1"))

        mine = await repo.find_all(log.ref_id)
        both = await repo.find_all([log.ref_id, bob_log.ref_id])

    assert sorted(s.timeline for s in mine) == ["Lifetime", "t1"]
    assert len(both) == 3


async def stats_are_found_in_a_time_range(world: World) -> None:
    """Of the period asked for, made between the two days, both included."""
    log = await score_log_of(world)
    for day in range(4):
        async with world.uow() as uow:
            repo = uow.get(ScoreStatsRepository)
            await repo.create(_stats(world, log.ref_id, _DAILY, f"d{day}"))
            await repo.create(_stats(world, log.ref_id, _WEEKLY, f"w{day}"))
        world.time.advance(days=1)

    async with world.uow() as uow:
        found = await uow.get(ScoreStatsRepository).find_all_in_timerange(
            log.ref_id,
            _DAILY,
            ADate.from_str("2026-06-16"),
            ADate.from_str("2026-06-17"),
        )

    assert sorted(s.timeline for s in found) == ["d1", "d2"]


async def stats_are_found_by_their_keys(world: World) -> None:
    """All at once, the lifetime ones too; none for no keys."""
    log = await score_log_of(world)
    daily = _stats(world, log.ref_id, _DAILY, "t1")
    lifetime = _stats(world, log.ref_id, None, "Lifetime")
    other = _stats(world, log.ref_id, _WEEKLY, "t1")
    async with world.uow() as uow:
        repo = uow.get(ScoreStatsRepository)
        for stats in (daily, lifetime, other):
            await repo.create(stats)

        found = await repo.find_all_for_keys(
            [daily.key, lifetime.key, (log.ref_id, _YEARLY, "t1")]
        )
        assert await repo.find_all_for_keys([]) == []

    assert {s.key for s in found} == {daily.key, lifetime.key}


async def stats_are_upserted(world: World) -> None:
    """New ones are made, old ones changed, in one go."""
    log = await score_log_of(world)
    old = _stats(world, log.ref_id, None, "Lifetime", 1)
    async with world.uow() as uow:
        await uow.get(ScoreStatsRepository).create(old)
    new = _stats(world, log.ref_id, _DAILY, "t1", 2)
    async with world.uow() as uow:
        repo = uow.get(ScoreStatsRepository)
        await repo.upsert_all([dataclasses.replace(old, total_score=5), new])
        await repo.upsert_all([])
        found = await repo.find_all(log.ref_id)

    assert sorted((s.period is None, s.total_score) for s in found) == [
        (False, 2),
        (True, 5),
    ]


async def bests_are_kept_by_their_key(world: World) -> None:
    """Made once, saved, removed; the lifetime ones too."""
    log = await score_log_of(world)
    for period in (_YEARLY, None):
        best = _best(world, log.ref_id, period, "t1", _DAILY, 3)
        async with world.uow() as uow:
            await uow.get(ScorePeriodBestRepository).create(best)
        # A refused insert spoils the rest of a Postgres transaction.
        with pytest.raises(RecordAlreadyExistsError):
            async with world.uow() as uow:
                await uow.get(ScorePeriodBestRepository).create(best)
        async with world.uow() as uow:
            repo = uow.get(ScorePeriodBestRepository)
            assert await repo.load_by_key_optional(best.key) == best
            await repo.save(dataclasses.replace(best, total_score=7))
            loaded = await repo.load_by_key_optional(best.key)
            assert loaded is not None
            assert loaded.total_score == 7
            assert loaded.period == period
            await repo.remove(best.key)
            assert await repo.load_by_key_optional(best.key) is None
            with pytest.raises(RecordNotFoundError):
                await repo.remove(best.key)
            with pytest.raises(RecordNotFoundError):
                await repo.save(best)


async def bests_are_found_by_log_and_by_key(world: World) -> None:
    """The sub period is part of the key."""
    bob_log = await score_log_of(world, await another_user(world, "Bob"))
    log = await score_log_of(world)
    daily = _best(world, log.ref_id, None, "Lifetime", _DAILY)
    weekly = _best(world, log.ref_id, None, "Lifetime", _WEEKLY)
    bobs = _best(world, bob_log.ref_id, None, "Lifetime", _DAILY)
    async with world.uow() as uow:
        repo = uow.get(ScorePeriodBestRepository)
        for best in (daily, weekly, bobs):
            await repo.create(best)

        mine = await repo.find_all(log.ref_id)
        both = await repo.find_all([log.ref_id, bob_log.ref_id])
        found = await repo.find_all_for_keys(
            [daily.key, (log.ref_id, None, "Lifetime", _YEARLY)]
        )
        assert await repo.find_all_for_keys([]) == []

    assert {b.sub_period for b in mine} == {_DAILY, _WEEKLY}
    assert len(both) == 3
    assert [b.key for b in found] == [daily.key]


async def bests_are_upserted(world: World) -> None:
    """New ones are made, old ones changed, in one go."""
    log = await score_log_of(world)
    old = _best(world, log.ref_id, None, "Lifetime", _DAILY, 1)
    async with world.uow() as uow:
        await uow.get(ScorePeriodBestRepository).create(old)
    new = _best(world, log.ref_id, _YEARLY, "2026", _DAILY, 2)
    async with world.uow() as uow:
        repo = uow.get(ScorePeriodBestRepository)
        await repo.upsert_all([dataclasses.replace(old, total_score=5), new])
        await repo.upsert_all([])
        found = await repo.find_all(log.ref_id)

    assert sorted((b.period is None, b.total_score) for b in found) == [
        (False, 2),
        (True, 5),
    ]


def _streak_day(
    world: World, log_ref_id: EntityId, day: str, *ref_ids: str
) -> StreakDay:
    return dataclasses.replace(
        StreakDay.new_streak_day(
            world.domain_context(), log_ref_id, ADate.from_str(day)
        ),
        inbox_task_ref_ids=[EntityId(ref_id) for ref_id in ref_ids],
        habit_inbox_task_ref_ids=[EntityId(ref_id) for ref_id in ref_ids[:1]],
    )


async def streak_days_are_kept_by_their_key(world: World) -> None:
    """Made once, saved, removed."""
    log = await score_log_of(world)
    day = _streak_day(world, log.ref_id, "2026-06-15", "10", "11")
    async with world.uow() as uow:
        repository = uow.get(StreakDayRepository)
        await repository.create(day)
        assert await repository.load_by_key_optional(day.key) == day
        changed = _streak_day(world, log.ref_id, "2026-06-15", "11")
        await repository.save(changed)
        assert await repository.load_by_key_optional(day.key) == changed
        await repository.remove(day.key)
        assert await repository.load_by_key_optional(day.key) is None
        with pytest.raises(RecordNotFoundError):
            await repository.save(day)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(day.key)

    async with world.uow() as uow:
        await uow.get(StreakDayRepository).create(day)
    # A refused insert spoils the rest of a Postgres transaction.
    with pytest.raises(RecordAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get(StreakDayRepository).create(day)


async def streak_days_are_found_by_log_and_dates(world: World) -> None:
    """For one log or several, or between two days of one."""
    log = await score_log_of(world)
    other = await score_log_of(world, await another_user(world, "Bob"))
    days = [
        _streak_day(world, log.ref_id, day, "10")
        for day in ("2026-06-17", "2026-06-15", "2026-06-16", "2026-06-18")
    ]
    others = _streak_day(world, other.ref_id, "2026-06-16", "12")
    async with world.uow() as uow:
        repository = uow.get(StreakDayRepository)
        for day in [*days, others]:
            await repository.create(day)

        assert {day.key for day in await repository.find_all(log.ref_id)} == {
            day.key for day in days
        }
        assert len(await repository.find_all([log.ref_id, other.ref_id])) == 5
        between = await repository.find_all_between_dates(
            log.ref_id, ADate.from_str("2026-06-15"), ADate.from_str("2026-06-17")
        )

    assert between == [days[1], days[2], days[0]]


async def streak_days_are_upserted(world: World) -> None:
    """Made or changed in one go, and none is fine."""
    log = await score_log_of(world)
    changed = _streak_day(world, log.ref_id, "2026-06-15", "10", "11")
    new = _streak_day(world, log.ref_id, "2026-06-16", "12")
    async with world.uow() as uow:
        repository = uow.get(StreakDayRepository)
        await repository.create(_streak_day(world, log.ref_id, "2026-06-15", "10"))
        await repository.upsert_all([])
        await repository.upsert_all([changed, new])

        assert await repository.load_by_key_optional(changed.key) == changed
        assert await repository.load_by_key_optional(new.key) == new


def _streak_stats(
    world: World, log_ref_id: EntityId, kind: StreakKind, *runs: StreakRun
) -> StreakStats:
    return StreakStats.new_streak_stats(
        world.domain_context(), log_ref_id, kind, list(runs)
    )


async def streak_stats_are_kept_by_their_key(world: World) -> None:
    """Made once, saved, removed, with and without runs."""
    log = await score_log_of(world)
    none = _streak_stats(world, log.ref_id, StreakKind.ANY_TASK)
    some = _streak_stats(
        world, log.ref_id, StreakKind.ANY_TASK, june_run(3, 1, 3), june_run(1, 5, 5)
    )
    async with world.uow() as uow:
        repository = uow.get(StreakStatsRepository)
        await repository.create(none)
        assert await repository.load_by_key_optional(none.key) == none
        await repository.save(some)
        assert await repository.load_by_key_optional(none.key) == some
        await repository.remove(none.key)
        assert await repository.load_by_key_optional(none.key) is None
        with pytest.raises(RecordNotFoundError):
            await repository.save(none)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(none.key)

    async with world.uow() as uow:
        await uow.get(StreakStatsRepository).create(none)
    # A refused insert spoils the rest of a Postgres transaction.
    with pytest.raises(RecordAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get(StreakStatsRepository).create(none)


async def streak_stats_are_upserted_and_found_by_log(world: World) -> None:
    """Made or changed in one go, for one log or several."""
    log = await score_log_of(world)
    other = await score_log_of(world, await another_user(world, "Bob"))
    run = june_run(3, 1, 3)
    task = _streak_stats(world, log.ref_id, StreakKind.ANY_TASK, run)
    habit = _streak_stats(world, log.ref_id, StreakKind.ANY_HABIT)
    others = _streak_stats(world, other.ref_id, StreakKind.ANY_TASK, run)
    async with world.uow() as uow:
        repository = uow.get(StreakStatsRepository)
        await repository.create(_streak_stats(world, log.ref_id, StreakKind.ANY_TASK))
        await repository.upsert_all([])
        await repository.upsert_all([task, habit, others])

        found = await repository.find_all(log.ref_id)
        assert {stats.kind: stats for stats in found} == {
            StreakKind.ANY_TASK: task,
            StreakKind.ANY_HABIT: habit,
        }
        assert len(await repository.find_all([log.ref_id, other.ref_id])) == 3

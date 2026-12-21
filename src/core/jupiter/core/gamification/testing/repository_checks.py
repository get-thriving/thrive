"""What the gamification repositories do, on each backend. See ADR 0027."""

import dataclasses

import pytest
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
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
from jupiter.core.gamification.testing.builders import score_log_of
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
    world: World, logs: type, entries: type, stats: type, bests: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(ScoreLogRepository), logs)
        assert isinstance(uow.get_for(ScoreLog), logs)
        assert isinstance(uow.get(ScoreLogEntryRepository), entries)
        assert isinstance(uow.get_for(ScoreLogEntry), entries)
        assert isinstance(uow.get(ScoreStatsRepository), stats)
        assert isinstance(uow.get(ScorePeriodBestRepository), bests)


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

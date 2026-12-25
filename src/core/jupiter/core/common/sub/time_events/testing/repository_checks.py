"""What every repository of time events does, on each backend. See ADR 0027.

The repositories of SQLite and of Postgres are the same but for their SQL, so
their tests share these checks, each on a `World` of its own backend.
"""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
    TimeEventFullDaysBlockRepository,
    TimeEventFullDaysBlockStatsPerGroup,
)
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
    TimeEventInDayBlockRepository,
    TimeEventInDayBlockStatsPerGroup,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_full_days,
    an_event_in_day,
    store_big_plan_block,
    store_vacation_block,
    time_event_domain_ref_id,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.storage.repository import EntityNotFoundError

_PLAN_1 = EntityId("901")
_PLAN_2 = EntityId("902")
_TRIP_1 = EntityId("903")
_TRIP_2 = EntityId("904")


def _plan(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.BIG_PLAN.value, ref_id)


def _trip(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.VACATION.value, ref_id)


def _day(raw: str) -> ADate:
    return ADate.from_str(raw)


def _ids(
    blocks: list[TimeEventInDayBlock] | list[TimeEventFullDaysBlock],
) -> set[EntityId]:
    return {block.ref_id for block in blocks}


async def repositories_are(
    world: World, in_day_repository: type, full_days_repository: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(TimeEventInDayBlockRepository), in_day_repository)
        assert isinstance(
            uow.get(TimeEventFullDaysBlockRepository), full_days_repository
        )


async def in_day_blocks_are_found_by_owner(world: World) -> None:
    """One or all of an owner's, archived ones as asked, by day."""
    first = await store_big_plan_block(world, _PLAN_1, "2026-06-10")
    second = await store_big_plan_block(world, _PLAN_1, "2026-06-12")
    archived = await store_big_plan_block(world, _PLAN_2, "2026-06-11", archived=True)

    async with world.uow() as uow:
        repository = uow.get(TimeEventInDayBlockRepository)
        assert (await repository.load_for_owner(_plan(_PLAN_2), True)).ref_id == (
            archived.ref_id
        )
        assert (
            await repository.load_for_owner(_plan(_PLAN_2), JupiterArchivalReason.USER)
        ).ref_id == archived.ref_id
        assert (
            await repository.load_for_owner(
                _plan(_PLAN_2), [JupiterArchivalReason.USER]
            )
        ).ref_id == archived.ref_id
        with pytest.raises(EntityNotFoundError):
            await repository.load_for_owner(_plan(_PLAN_2))
        with pytest.raises(EntityNotFoundError):
            await repository.load_for_owner(_plan(EntityId("999")))

        find = repository.find_for_owner
        assert _ids(await find(_plan(_PLAN_1))) == {first.ref_id, second.ref_id}
        assert _ids(await find([_plan(_PLAN_1), _plan(_PLAN_2)])) == {
            first.ref_id,
            second.ref_id,
        }
        assert _ids(await find(_plan(_PLAN_2), allow_archived=True)) == {
            archived.ref_id
        }
        assert (
            _ids(await find(_plan(_PLAN_2), allow_archived=JupiterArchivalReason.GC))
            == set()
        )
        assert _ids(
            await find(_plan(_PLAN_2), allow_archived=[JupiterArchivalReason.USER])
        ) == {archived.ref_id}
        assert _ids(
            await find(
                _plan(_PLAN_1),
                start_date=_day("2026-06-11"),
                end_date=_day("2026-06-12"),
            )
        ) == {second.ref_id}
        assert _ids(await find(_plan(_PLAN_1), start_date=_day("2026-06-11"))) == {
            second.ref_id
        }
        assert _ids(await find(_plan(_PLAN_1), end_date=_day("2026-06-10"))) == {
            first.ref_id
        }


async def in_day_blocks_are_found_and_counted_by_day(world: World) -> None:
    """Both days included, archived ones left out."""
    domain_ref_id = await time_event_domain_ref_id(world)
    first = await store_big_plan_block(world, _PLAN_1, "2026-06-10")
    second = await store_big_plan_block(world, _PLAN_1, "2026-06-12")
    third = await store_big_plan_block(world, _PLAN_2, "2026-06-12")
    await store_big_plan_block(world, _PLAN_2, "2026-06-11", archived=True)
    await store_big_plan_block(world, _PLAN_2, "2026-06-13")

    async with world.uow() as uow:
        repository = uow.get(TimeEventInDayBlockRepository)
        found = await repository.find_all_between(
            domain_ref_id, _day("2026-06-10"), _day("2026-06-12")
        )
        assert _ids(found) == {first.ref_id, second.ref_id, third.ref_id}
        assert (
            await repository.find_all_between(
                EntityId("999"), _day("2026-06-10"), _day("2026-06-12")
            )
            == []
        )
        stats = await repository.stats_for_all_between(
            domain_ref_id, _day("2026-06-12"), _day("2026-06-12")
        )
    assert sorted(stats.per_groups, key=lambda group: group.cnt) == [
        TimeEventInDayBlockStatsPerGroup(
            date=_day("2026-06-12"), entity_tag="BigPlan", cnt=1
        ),
        TimeEventInDayBlockStatsPerGroup(
            date=_day("2026-06-12"), entity_tag="BigPlan", cnt=1
        ),
    ]


async def full_days_blocks_are_found_by_owner(world: World) -> None:
    """Archived ones as asked, and those that overlap a range of days."""
    june = await store_vacation_block(world, _TRIP_1, "2026-06-10", "2026-06-14")
    july = await store_vacation_block(world, _TRIP_1, "2026-07-01", "2026-07-03")
    archived = await store_vacation_block(
        world, _TRIP_2, "2026-06-01", "2026-06-02", archived=True
    )

    async with world.uow() as uow:
        repository = uow.get(TimeEventFullDaysBlockRepository)
        assert (await repository.load_for_owner(_trip(_TRIP_2), True)).ref_id == (
            archived.ref_id
        )
        assert (
            await repository.load_for_owner(_trip(_TRIP_2), JupiterArchivalReason.USER)
        ).ref_id == archived.ref_id
        assert (
            await repository.load_for_owner(
                _trip(_TRIP_2), [JupiterArchivalReason.USER]
            )
        ).ref_id == archived.ref_id
        with pytest.raises(EntityNotFoundError):
            await repository.load_for_owner(_trip(_TRIP_2))

        find = repository.find_for_owner
        assert _ids(await find(_trip(_TRIP_1))) == {june.ref_id, july.ref_id}
        assert _ids(await find([_trip(_TRIP_1), _trip(_TRIP_2)], True)) == {
            june.ref_id,
            july.ref_id,
            archived.ref_id,
        }
        assert _ids(await find(_trip(_TRIP_2), JupiterArchivalReason.GC)) == set()
        assert _ids(await find(_trip(_TRIP_2), [JupiterArchivalReason.USER])) == {
            archived.ref_id
        }
        for start, end, expected in [
            ("2026-06-08", "2026-06-11", {june.ref_id}),
            ("2026-06-13", "2026-06-20", {june.ref_id}),
            ("2026-06-11", "2026-06-12", {june.ref_id}),
            ("2026-06-15", "2026-06-30", set()),
            ("2026-06-01", "2026-07-01", {june.ref_id, july.ref_id}),
        ]:
            assert (
                _ids(
                    await find(
                        _trip(_TRIP_1), start_date=_day(start), end_date=_day(end)
                    )
                )
                == expected
            ), (start, end)


async def full_days_blocks_are_found_and_counted_by_overlap(world: World) -> None:
    """A block counts on the day it starts."""
    domain_ref_id = await time_event_domain_ref_id(world)
    june = await store_vacation_block(world, _TRIP_1, "2026-06-10", "2026-06-14")
    await store_vacation_block(world, _TRIP_1, "2026-07-01", "2026-07-03")
    await store_vacation_block(
        world, _TRIP_2, "2026-06-11", "2026-06-12", archived=True
    )

    async with world.uow() as uow:
        repository = uow.get(TimeEventFullDaysBlockRepository)
        found = await repository.find_all_between(
            domain_ref_id, _day("2026-06-12"), _day("2026-06-20")
        )
        stats = await repository.stats_for_all_between(
            domain_ref_id, _day("2026-06-12"), _day("2026-06-20")
        )
    assert _ids(found) == {june.ref_id}
    assert stats.per_groups == [
        TimeEventFullDaysBlockStatsPerGroup(
            date=_day("2026-06-10"), entity_tag="Vacation", cnt=1
        )
    ]


async def schedule_blocks_are_seen_by_stream_or_by_access(world: World) -> None:
    """A published stream shows its events; a user sees the events they may read."""
    stream = await a_schedule_stream(world)
    in_day = await an_event_in_day(world, stream, "2026-06-15")
    full_days = await an_event_full_days(world, stream, "2026-06-15", 2)
    await store_big_plan_block(world, _PLAN_1, "2026-06-15")
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    bobs_stream = await a_schedule_stream(world, as_user=bob)
    bobs = await an_event_in_day(world, bobs_stream, "2026-06-15", as_user=bob)
    june_15, june_16 = _day("2026-06-15"), _day("2026-06-16")

    async with world.uow() as uow:
        in_day_repository = uow.get(TimeEventInDayBlockRepository)
        full_days_repository = uow.get(TimeEventFullDaysBlockRepository)

        async def seen(streams: list[EntityId], user: EntityId | None) -> set[EntityId]:
            in_day_blocks = (
                await in_day_repository.find_all_for_visible_schedule_events_between(
                    june_15, june_16, streams, user
                )
            )
            full_days_blocks = (
                await full_days_repository.find_all_for_visible_schedule_events_between(
                    june_16, june_16, streams, user
                )
            )
            return _ids(in_day_blocks) | _ids(full_days_blocks)

        mine = {
            in_day.new_time_event_in_day_block.ref_id,
            full_days.new_time_event_full_day_block.ref_id,
        }
        assert await seen([stream], None) == mine
        assert await seen([], world.user_ref_id) == mine
        assert await seen([], None) == set()
        bobs_block = bobs.new_time_event_in_day_block.ref_id
        assert await seen([stream, bobs_stream], None) == mine | {bobs_block}
        assert await seen([], bob) == {bobs_block}

"""Tests for the moment progress is worked out at."""

from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.progress.moment import InitiativeMoment
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.update_action import UpdateAction


async def _moment(
    world: World, at: Timestamp, finished_at: Timestamp | None = None
) -> InitiativeMoment:
    """A moment of an initiative that runs from April to June 2026."""
    initiative = await an_initiative(
        world, start_date=InitiativeDate("2026-04"), end_date=InitiativeDate("2026-Q2")
    )
    if finished_at is not None:
        initiative = initiative.update(
            make_domain_context(finished_at),
            name=UpdateAction.do_nothing(),
            status=UpdateAction.change_to(InitiativeStatus.FINISHED),
            aspect_ref_id=UpdateAction.do_nothing(),
            chapter_ref_id=UpdateAction.do_nothing(),
            goal_ref_id=UpdateAction.do_nothing(),
            is_key=UpdateAction.do_nothing(),
            start_date=UpdateAction.do_nothing(),
            end_date=UpdateAction.do_nothing(),
        )
    return InitiativeMoment.of(initiative, await world.user(), at)


def _at(month: int, day: int) -> Timestamp:
    return Timestamp.from_components(2026, month, day, 9, 0)


async def test_it_is_today_while_the_initiative_runs(world: World) -> None:
    """Today is not over, so it has not passed."""
    moment = await _moment(world, _at(5, 10))

    assert moment.start == ADate.from_str("2026-04-01")
    assert moment.end == ADate.from_str("2026-06-30")
    assert moment.day == ADate.from_str("2026-05-10")
    assert not moment.is_settled
    assert not moment.is_before_the_start
    assert moment.has_passed(ADate.from_str("2026-05-09"))
    assert not moment.has_passed(ADate.from_str("2026-05-10"))
    assert moment.counts(_at(5, 10))


async def test_before_the_start_there_is_nothing_to_judge(world: World) -> None:
    """From its first day there is."""
    assert (await _moment(world, _at(3, 31))).is_before_the_start
    assert not (await _moment(world, _at(4, 1))).is_before_the_start


async def test_after_the_end_it_stays_at_the_end(world: World) -> None:
    """Which has passed, and is the last day looked at."""
    on_the_last_day = await _moment(world, _at(6, 30))
    moment = await _moment(world, _at(9, 1))

    assert not on_the_last_day.is_settled
    assert not on_the_last_day.has_passed(on_the_last_day.end)
    assert moment.is_settled
    assert moment.day == moment.end
    assert moment.has_passed(moment.end)


async def test_once_finished_it_stays_where_it_was(world: World) -> None:
    """Though there was time left, what comes later does not count."""
    moment = await _moment(world, _at(6, 20), finished_at=_at(5, 10))

    assert moment.is_settled
    assert moment.day == ADate.from_str("2026-05-10")
    assert not moment.has_passed(ADate.from_str("2026-05-10"))
    assert moment.counts(_at(5, 10))
    assert not moment.counts(_at(5, 11))


async def test_one_finished_before_its_start_is_settled(world: World) -> None:
    """There is nothing more to come of it."""
    moment = await _moment(world, _at(6, 20), finished_at=_at(3, 1))

    assert moment.is_settled
    assert not moment.is_before_the_start


async def test_one_finished_late_stays_at_the_end(world: World) -> None:
    """The days after it are not its own."""
    moment = await _moment(world, _at(9, 1), finished_at=_at(8, 1))

    assert moment.day == moment.end
    assert moment.has_passed(moment.end)

"""Tests for the command that shows the calendar of a period."""

from pathlib import Path

from jupiter.cli.command.calendar_show import CalendarShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.calendar.testing.builders import a_birthday
from jupiter.core.apps.schedule.testing.builders import (
    an_event_full_days,
    an_event_in_day,
    the_first_stream,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World


async def test_shows_the_events_of_the_week(world: World, tmp_path: Path) -> None:
    """Occasions and the events of the schedule each sit under their own kind."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, True)
    await a_birthday(world, "2026-06-17")
    stream = await the_first_stream(world)
    await an_event_full_days(world, stream, "Conference", "2026-06-16")
    await an_event_in_day(world, stream, "Stand-up", "2026-06-15")

    shown = await run_command(
        world, tmp_path, CalendarShow, "--right-now", "2026-06-15", "--period", "weekly"
    )
    full_days, in_day = shown.split("In Day Events")
    assert full_days.startswith("📅 Weekly calendar for 2026-06-15")
    assert "Grace: " in full_days
    assert "Conference from 2026-06-16 to 2026-06-18 for stream Work" in full_days
    assert (
        "Stand-up from 2026-06-15 at 09:00 that lasts for 60 minutes for stream Work"
        in in_day
    )


async def test_shows_the_stats_of_the_subperiods_when_asked(
    world: World, tmp_path: Path
) -> None:
    """--stats-subperiod counts what happened on each day of the week."""
    shown = await run_command(
        world,
        tmp_path,
        CalendarShow,
        "--right-now",
        "2026-06-15",
        "--period",
        "weekly",
        "--stats-subperiod",
        "daily",
    )
    stats = shown.split("Stats")[1]
    assert stats.count("From 2026-06-") == 7
    assert "0 scheduled in day events" in stats


async def test_says_the_buffers_kept_around_an_event(
    world: World, tmp_path: Path
) -> None:
    """The minutes kept before or after an event, or both, follow it."""
    stream = await the_first_stream(world)
    await an_event_in_day(world, stream, "Stand-up", buffer_before_mins=10)
    await an_event_in_day(world, stream, "Lunch", buffer_after_mins=15)
    await an_event_in_day(
        world, stream, "Review", buffer_before_mins=5, buffer_after_mins=20
    )

    shown = await run_command(
        world, tmp_path, CalendarShow, "--right-now", "2026-06-15", "--period", "weekly"
    )

    assert "60 minutes with a buffer of 10 minutes before for stream" in shown
    assert "60 minutes with a buffer of 15 minutes after for stream" in shown
    assert (
        "60 minutes with a buffer of 5 minutes before and 20 minutes after for stream"
        in shown
    )


async def test_a_month_has_its_stats_but_no_events(
    world: World, tmp_path: Path
) -> None:
    """Only a day or a week lists the events; longer periods are counted."""
    shown = await run_command(
        world,
        tmp_path,
        CalendarShow,
        "--right-now",
        "2026-06-15",
        "--period",
        "monthly",
        "--stats-subperiod",
        "weekly",
    )

    assert "Full Days Events" not in shown
    assert "Stats" in shown

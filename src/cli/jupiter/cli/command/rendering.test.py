"""Tests for how the CLI turns the things it shows into text."""

import dataclasses

import pytest
from jupiter.cli.command.rendering import (
    big_plan_status_to_rich_text,
    boolean_to_rich_text,
    email_task_subject_to_rich_text,
    entity_summary_snippet_to_rich_text,
    gen_params_to_rich_text,
    generation_extra_info_to_rich_text,
    inbox_task_status_to_rich_text,
    inbox_task_summary_to_rich_text,
    new_streak_days_to_rich_text,
    occasion_date_to_rich_text,
    slack_task_message_to_rich_text,
    user_score_overview_to_rich,
    user_score_to_rich,
    user_streak_overview_to_rich,
)
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.recurring_task_skip_rule import RecurringTaskSkipRule
from jupiter.core.common.streak_run import StreakRun
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.common.timezone import UTC
from jupiter.core.gamification.record_streak_result import RecordStreakResult
from jupiter.core.gamification.user_score_overview import (
    UserScore,
    UserScoreOverview,
)
from jupiter.core.gamification.user_streak import UserStreak
from jupiter.core.gamification.user_streak_overview import UserStreakOverview
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from rich.console import Console
from rich.tree import Tree


def _printed(tree: Tree) -> str:
    console = Console(record=True, width=200, color_system=None)
    console.print(tree)
    return console.export_text()


@pytest.mark.parametrize(
    ("status", "icon"),
    [
        (InboxTaskStatus.NOT_STARTED, "🔧"),
        (InboxTaskStatus.IN_PROGRESS, "🚧"),
        (InboxTaskStatus.BLOCKED, "⭕"),
        (InboxTaskStatus.NOT_DONE, "⛔"),
        (InboxTaskStatus.DONE, "✅"),
    ],
)
def test_each_status_of_a_task_has_its_icon(status: InboxTaskStatus, icon: str) -> None:
    """The same icons for an inbox task and a big plan."""
    assert inbox_task_status_to_rich_text(status).plain == icon
    assert (
        big_plan_status_to_rich_text(BigPlanStatus(status.value), False).plain == icon
    )


def test_an_archived_task_is_ticked_if_done_and_an_empty_box_if_not() -> None:
    """What it was left at no longer matters, only whether it was done."""
    assert inbox_task_status_to_rich_text(InboxTaskStatus.DONE, True).plain == "☑️ "
    assert inbox_task_status_to_rich_text(InboxTaskStatus.BLOCKED, True).plain == "🔲"
    assert big_plan_status_to_rich_text(BigPlanStatus.DONE, True).plain == "☑️ "
    assert big_plan_status_to_rich_text(BigPlanStatus.IN_PROGRESS, True).plain == "🔲"


async def test_an_inbox_task_is_summed_up_with_its_dates(world: World) -> None:
    """Its status, id and name, then when it can start and when it is due."""
    task = await a_todo_task(world, "Buy milk")

    assert inbox_task_summary_to_rich_text(task).plain == "🔧 #1 Buy milk"
    dated = dataclasses.replace(
        task,
        actionable_date=ADate.from_str("2026-06-16"),
        due_date=ADate.from_str("2026-06-20"),
    )
    assert (
        inbox_task_summary_to_rich_text(dated).plain
        == "🔧 #1 Buy milk From 2026-06-16 Due at 2026-06-20"
    )
    archived = inbox_task_summary_to_rich_text(dataclasses.replace(task, archived=True))
    assert archived.plain == "🔲 #1 Buy milk"
    assert archived.spans[-1].style == "grey62"


def test_a_message_is_put_on_one_line_and_cut_when_long() -> None:
    """A Slack message or an email subject shows in a hundred characters at most."""
    assert (
        slack_task_message_to_rich_text("  Lunch\n  on Friday?  ").plain
        == " said 💬 Lunch on Friday?"
    )
    assert email_task_subject_to_rich_text("Lunch\non Friday?").plain == (
        " on 💬 Lunch on Friday?"
    )
    long = "x" * 101
    assert slack_task_message_to_rich_text(long).plain == " said 💬 " + "x" * 98 + "..."
    assert email_task_subject_to_rich_text(long).plain == " on 💬 " + "x" * 98 + "..."
    assert slack_task_message_to_rich_text("x" * 100).plain == " said 💬 " + "x" * 100


def test_a_score_counts_the_tasks_and_big_plans_it_came_from() -> None:
    """The counts show only when there are some."""
    assert user_score_to_rich(UserScore(0, 0, 0)).plain == "0"
    assert user_score_to_rich(UserScore(12, 2, 1)).plain == "12 📥 2 🌍 1"


def test_the_score_table_gives_each_period_its_own_score() -> None:
    """Today, this week, month, quarter and year each have their score."""
    overview = dataclasses.replace(
        UserScoreOverview.empty(),
        daily_score=UserScore(1, 0, 0),
        weekly_score=UserScore(2, 0, 0),
        monthly_score=UserScore(3, 0, 0),
        quarterly_score=UserScore(4, 0, 0),
        yearly_score=UserScore(5, 0, 0),
        lifetime_score=UserScore(6, 0, 0),
    )

    rows = {
        line.split("│")[1].strip(): line.split("│")[2].strip()
        for line in _printed(user_score_overview_to_rich(overview)).splitlines()
        if line.count("│") >= 3 and "Period" not in line
    }

    assert rows == {
        "Daily": "1",
        "Weekly": "2",
        "Monthly": "3",
        "Quarterly": "4",
        "Yearly": "5",
        "Lifetime": "6",
    }


def _streak(days: int) -> UserStreak:
    run = StreakRun(days, ADate.from_str("2026-06-01"), ADate.from_str("2026-06-15"))
    return UserStreak(
        current_run=run if days else None, last_run=None, best_run=run, has_today=True
    )


def _streaks(
    any_habit: UserStreak | None = None, vacation_until: ADate | None = None
) -> UserStreakOverview:
    return UserStreakOverview(
        today=ADate.from_str("2026-06-15"),
        any_task=_streak(5),
        any_habit=any_habit,
        vacation_until=vacation_until,
    )


@pytest.mark.parametrize(
    ("any_task", "any_habit", "shown"),
    [
        (True, True, "🔥 It's day 5 of your streak and day 2 with a habit!"),
        (True, False, "🔥 It's day 5 of your streak!"),
        (False, True, "🔥 It's day 2 with a habit!"),
        (False, False, None),
    ],
)
def test_new_days_of_the_streaks_are_told(
    any_task: bool, any_habit: bool, shown: str | None
) -> None:
    """Of the ones that have one."""
    text = new_streak_days_to_rich_text(
        RecordStreakResult(
            has_new_any_task_day=any_task,
            has_new_any_habit_day=any_habit,
            streak_overview=_streaks(_streak(2)),
        )
    )

    assert (text.plain if text else None) == shown


def test_the_streaks_are_shown_with_their_best() -> None:
    """The habits' one if there are habits, and a vacation if they are on one."""
    plain = _printed(user_streak_overview_to_rich(_streaks()))
    full = _printed(
        user_streak_overview_to_rich(
            _streaks(_streak(2), vacation_until=ADate.from_str("2026-06-20"))
        )
    )

    assert "Any task: current 5, best 5" in plain
    assert "Any habit" not in plain
    assert "Paused" not in plain
    assert "Any habit: current 2, best 2" in full
    assert "Paused until 2026-06-20" in full


def test_the_found_words_of_a_snippet_are_marked() -> None:
    """The search marks what it found, and only the text is left to show."""
    assert (
        entity_summary_snippet_to_rich_text("Buy [found]milk[/found] today").plain
        == "Buy milk today"
    )


def test_a_flag_is_ticked_or_crossed() -> None:
    """On or off, with its label."""
    assert boolean_to_rich_text(True, "chores").plain == "✅ chores"
    assert boolean_to_rich_text(False, "chores").plain == "⛔ chores"


def test_an_occasion_says_its_kind_and_day() -> None:
    """A birthday is on its day of the year."""
    assert (
        occasion_date_to_rich_text(
            OccasionKind.BIRTHDAY, Birthday(day=9, month=12)
        ).plain
        == f"Birthday on {Birthday(day=9, month=12)}"
    )


def test_gen_params_say_how_often_of_what_kind_and_when() -> None:
    """The period, kind and difficulty always, the rules and days when set."""
    yearly = RecurringTaskPeriod.YEARLY
    bare = RecurringTaskGenParams(
        period=yearly,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=None,
    )
    full = dataclasses.replace(
        bare,
        skip_rule=RecurringTaskSkipRule.do_even(),
        actionable_from_day=RecurringTaskDueAtDay.build(yearly, 3),
        actionable_from_month=RecurringTaskDueAtMonth.build(yearly, 2),
        due_at_day=RecurringTaskDueAtDay.build(yearly, 10),
        due_at_month=RecurringTaskDueAtMonth.build(yearly, 4),
    )

    assert gen_params_to_rich_text(bare).plain == "Yearly Regular Easy"
    assert gen_params_to_rich_text(full).plain == (
        "Yearly Regular Easy Skip even From day 3 From month 2"
        " Due at day 10 Due at month 4"
    )


def test_generation_extras_say_what_a_pushed_task_asks_for() -> None:
    """Its kind and difficulty, and the name and days when it sets them."""
    bare = PushGenerationExtraInfo(
        timezone=UTC,
        name=None,
        status=None,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=None,
    )
    full = dataclasses.replace(
        bare,
        name=InboxTaskName("Review the plan"),
        actionable_date=ADate.from_str("2026-06-16"),
        due_date=ADate.from_str("2026-06-19"),
    )

    assert generation_extra_info_to_rich_text(bare).plain == "Regular Easy"
    assert generation_extra_info_to_rich_text(full).plain == (
        "name=Review the plan Regular Easy From 2026-06-16 Due at 2026-06-19"
    )

"""Tests for how the CLI turns the things it shows into text."""

import dataclasses

import pytest
from jupiter.cli.command.rendering import (
    big_plan_status_to_rich_text,
    boolean_to_rich_text,
    email_task_subject_to_rich_text,
    entity_summary_snippet_to_rich_text,
    inbox_task_status_to_rich_text,
    inbox_task_summary_to_rich_text,
    occasion_date_to_rich_text,
    slack_task_message_to_rich_text,
    user_score_overview_to_rich,
    user_score_to_rich,
)
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_todo_task
from jupiter.core.gamification.user_score_overview import (
    UserScore,
    UserScoreOverview,
)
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

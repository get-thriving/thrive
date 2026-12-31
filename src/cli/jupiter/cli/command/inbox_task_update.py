"""UseCase for updating inbox tasks."""

from jupiter.cli.command.rendering import new_streak_days_to_rich_text
from jupiter.cli.config import JupiterLoggedInMutationCommand
from jupiter.core.common.sub.inbox_tasks.use_case.update import (
    InboxTaskUpdateResult,
    InboxTaskUpdateUseCase,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from rich.console import Console
from rich.text import Text


class InboxTaskUpdate(
    JupiterLoggedInMutationCommand[InboxTaskUpdateUseCase, InboxTaskUpdateResult]
):
    """UseCase class for updating inbox tasks."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInMutationContext,
        result: InboxTaskUpdateResult,
    ) -> None:
        texts: list[Text] = []

        if result.record_score_result is not None:
            if result.record_score_result.latest_task_score > 0:
                color = "green"
                rich_text = Text("⭐ Great! You scored ")
            else:
                color = "red"
                rich_text = Text("😿 snap! You lost ")

            points = (
                "points"
                if abs(result.record_score_result.latest_task_score) > 1
                else "point"
            )

            rich_text.append(
                f"{abs(result.record_score_result.latest_task_score)} {points}! ",
                style=f"bold {color}",
            )
            if result.record_score_result.has_lucky_puppy_bonus:
                rich_text.append(
                    "You got a 🐶lucky puppy🐶 bonus! ",
                    style="bold green",
                )
            score_overview = result.record_score_result.score_overview
            rich_text.append(
                f"Which brings your total for today to {score_overview.daily_score.total_score}"
                f" and for this week to {score_overview.weekly_score.total_score}."
            )

            texts.append(rich_text)

        if result.record_streak_result is not None:
            streak_text = new_streak_days_to_rich_text(result.record_streak_result)
            if streak_text is not None:
                texts.append(streak_text)

        if texts:
            self.mark_postscript(Text(" ").join(texts))

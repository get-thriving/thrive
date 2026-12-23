"""UseCase for updating big plans."""

from jupiter.cli.config import JupiterLoggedInMutationCommand
from jupiter.core.apps.big_plans.use_case.update import (
    BigPlanUpdateResult,
    BigPlanUpdateUseCase,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from rich.console import Console
from rich.text import Text


class BigPlanUpdate(
    JupiterLoggedInMutationCommand[BigPlanUpdateUseCase, BigPlanUpdateResult]
):
    """UseCase class for updating big plans."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInMutationContext,
        result: BigPlanUpdateResult,
    ) -> None:
        if result.record_score_result is not None:
            if result.record_score_result.latest_task_score > 0:
                color = "green"
                rich_text = Text("Congratulations! ")
            else:
                color = "red"
                rich_text = Text("Ah snap! ")

            points = (
                "points"
                if abs(result.record_score_result.latest_task_score) > 1
                else "point"
            )

            rich_text.append(
                f"You scored {result.record_score_result.latest_task_score} {points}. ",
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

            self.mark_postscript(rich_text)

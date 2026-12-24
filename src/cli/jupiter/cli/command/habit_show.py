"""UseCase for showing the habits."""

from typing import cast

from jupiter.cli.command.rendering import (
    aspect_to_rich_text,
    entity_id_to_rich_text,
    gen_params_to_rich_text,
    inbox_task_summary_to_rich_text,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.apps.habits.sub.habit.use_case.find import (
    HabitFindResult,
    HabitFindUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.adate import ADate
from rich.console import Console
from rich.text import Text
from rich.tree import Tree


class HabitShow(JupiterLoggedInReadonlyCommand[HabitFindUseCase, HabitFindResult]):
    """UseCase class for showing the habits."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: HabitFindResult,
    ) -> None:
        rich_tree = Tree("💪️ Habits", guide_style="bold bright_blue")

        sorted_habits = sorted(
            result.entries,
            key=lambda ce: (
                ce.habit.archived,
                ce.habit.suspended,
                ce.habit.gen_params.period,
                ce.habit.gen_params.eisen,
                ce.habit.gen_params.difficulty,
            ),
        )

        for habit_entry in sorted_habits:
            habit = habit_entry.habit
            aspect = cast(Aspect, habit_entry.aspect)
            inbox_tasks = habit_entry.inbox_tasks

            habit_text = Text("")
            habit_text.append(entity_id_to_rich_text(habit.ref_id))
            if habit.is_key:
                habit_text.append(" 🔑")
            habit_text.append(f" {habit.name}")

            habit_info_text = gen_params_to_rich_text(habit.gen_params)

            if aspect is not None and context.workspace.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                habit_info_text.append(" ")
                habit_info_text.append(aspect_to_rich_text(aspect.name))

            if habit.suspended:
                habit_text.stylize("yellow")
                habit_info_text.append(" #suspended")
                habit_info_text.stylize("yellow")

            if habit.archived:
                habit_text.stylize("gray62")
                habit_info_text.stylize("gray62")

            habit_tree = rich_tree.add(
                habit_text,
                guide_style="gray62" if habit.archived else "blue",
            )
            habit_tree.add(habit_info_text)

            if inbox_tasks is None or len(inbox_tasks) == 0:
                continue

            sorted_inbox_tasks = sorted(
                inbox_tasks,
                key=lambda it: (
                    it.archived,
                    it.status,
                    it.due_date if it.due_date else ADate.from_str("2100-01-01"),
                ),
            )

            for inbox_task in sorted_inbox_tasks:
                inbox_task_text = inbox_task_summary_to_rich_text(inbox_task)
                habit_tree.add(inbox_task_text)

        console.print(rich_tree)

"""UseCase for showing the chores."""

from typing import cast

from jupiter.cli.command.rendering import (
    aspect_to_rich_text,
    end_date_to_rich_text,
    entity_id_to_rich_text,
    gen_params_to_rich_text,
    inbox_task_summary_to_rich_text,
    start_date_to_rich_text,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.apps.chores.use_case.find import ChoreFindResult, ChoreFindUseCase
from jupiter.core.apps.life_plan.sub.aspects.root import Aspect
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.adate import ADate
from rich.console import Console
from rich.text import Text
from rich.tree import Tree


class ChoreShow(JupiterLoggedInReadonlyCommand[ChoreFindUseCase, ChoreFindResult]):
    """UseCase class for showing the chores."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: ChoreFindResult,
    ) -> None:
        rich_tree = Tree("♻️  Chores", guide_style="bold bright_blue")

        sorted_chores = sorted(
            result.entries,
            key=lambda ce: (
                ce.chore.archived,
                ce.chore.suspended,
                ce.chore.gen_params.period,
                ce.chore.gen_params.eisen,
                ce.chore.gen_params.difficulty,
            ),
        )

        for chore_entry in sorted_chores:
            chore = chore_entry.chore
            aspect = cast(Aspect, chore_entry.aspect)
            inbox_tasks = chore_entry.inbox_tasks

            chore_text = Text("")
            chore_text.append(entity_id_to_rich_text(chore.ref_id))
            if chore.is_key:
                chore_text.append(" 🔑")
            chore_text.append(f" {chore.name}")

            chore_info_text = gen_params_to_rich_text(chore.gen_params)

            if chore.start_at_date:
                chore_info_text.append(" ")
                chore_info_text.append(start_date_to_rich_text(chore.start_at_date))

            if chore.end_at_date:
                chore_info_text.append(" ")
                chore_info_text.append(end_date_to_rich_text(chore.end_at_date))

            if aspect is not None and context.workspace.is_feature_available(
                WorkspaceFeature.LIFE_PLAN
            ):
                chore_info_text.append(" ")
                chore_info_text.append(aspect_to_rich_text(aspect.name))

            if chore.suspended:
                chore_text.stylize("yellow")
                chore_info_text.append(" #suspended")
                chore_info_text.stylize("yellow")

            if chore.archived:
                chore_text.stylize("gray62")
                chore_info_text.stylize("gray62")

            chore_tree = rich_tree.add(
                chore_text,
                guide_style="gray62" if chore.archived else "blue",
            )
            chore_tree.add(chore_info_text)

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
                chore_tree.add(inbox_task_text)

        console.print(rich_tree)

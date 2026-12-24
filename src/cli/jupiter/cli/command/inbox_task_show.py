"""UseCase for showing the inbox tasks."""

from jupiter.cli.command.rendering import (
    actionable_date_to_rich_text,
    difficulty_to_rich_text,
    due_date_to_rich_text,
    eisen_to_rich_text,
    entity_id_to_rich_text,
    inbox_task_status_to_rich_text,
    parent_entity_name_to_rich_text,
    source_to_rich_text,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.common.sub.inbox_tasks.use_case.find import (
    InboxTaskFindResult,
    InboxTaskFindUseCase,
)
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.framework.base.adate import ADate
from rich.console import Console
from rich.text import Text
from rich.tree import Tree


class InboxTaskShow(
    JupiterLoggedInReadonlyCommand[InboxTaskFindUseCase, InboxTaskFindResult]
):
    """UseCase class for showing the inbox tasks."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: InboxTaskFindResult,
    ) -> None:
        sorted_inbox_tasks = sorted(
            result.entries,
            key=lambda it: (
                it.inbox_task.archived,
                it.inbox_task.eisen,
                it.inbox_task.status,
                it.inbox_task.due_date or ADate.from_str("2100-01-01"),
                it.inbox_task.difficulty,
            ),
        )

        rich_tree = Tree("📥 Inbox Tasks", guide_style="bold bright_blue")

        for inbox_task_entry in sorted_inbox_tasks:
            inbox_task = inbox_task_entry.inbox_task
            habit = inbox_task_entry.habit
            chore = inbox_task_entry.chore
            big_plan = inbox_task_entry.big_plan
            metric = inbox_task_entry.metric
            person = inbox_task_entry.person
            slack_task = inbox_task_entry.slack_task
            email_task = inbox_task_entry.email_task

            inbox_task_text = inbox_task_status_to_rich_text(
                inbox_task.status,
                inbox_task.archived,
            )
            inbox_task_text.append(" ")
            inbox_task_text.append(entity_id_to_rich_text(inbox_task.ref_id))
            if inbox_task.is_key:
                inbox_task_text.append(" 🔑")
            inbox_task_text.append(f" {inbox_task.name}")

            inbox_task_info_text = Text("")
            inbox_task_info_text.append(source_to_rich_text(inbox_task.owner.the_type))

            inbox_task_info_text.append(" ")
            inbox_task_info_text.append(eisen_to_rich_text(inbox_task.eisen))

            if inbox_task.difficulty:
                inbox_task_info_text.append(" ")
                inbox_task_info_text.append(
                    difficulty_to_rich_text(inbox_task.difficulty),
                )

            # A person is named by its contact; its own name is a placeholder.
            person_name = (
                inbox_task_entry.contact.name
                if inbox_task_entry.contact is not None
                else person.name if person is not None else None
            )
            # Find leaves out the tasks of features that are off, so a task's
            # parent is one the workspace uses.
            parent_name = next(
                (
                    name
                    for name in (
                        habit.name if habit else None,
                        chore.name if chore else None,
                        big_plan.name if big_plan else None,
                        metric.name if metric else None,
                        person_name,
                        slack_task.name if slack_task else None,
                        email_task.name if email_task else None,
                    )
                    if name is not None
                ),
                None,
            )
            if parent_name is not None:
                inbox_task_info_text.append(" ")
                inbox_task_info_text.append(
                    parent_entity_name_to_rich_text(parent_name)
                )

            if inbox_task.actionable_date:
                inbox_task_info_text.append(" ")
                inbox_task_info_text.append(
                    actionable_date_to_rich_text(inbox_task.actionable_date),
                )

            if inbox_task.due_date:
                inbox_task_info_text.append(" ")
                inbox_task_info_text.append(due_date_to_rich_text(inbox_task.due_date))

            if inbox_task.archived:
                inbox_task_text.stylize("gray62")
                inbox_task_info_text.stylize("gray62")

            inbox_task_tree = rich_tree.add(
                inbox_task_text,
                guide_style="gray62" if inbox_task.archived else "blue",
            )
            inbox_task_tree.add(inbox_task_info_text)

        console.print(rich_tree)

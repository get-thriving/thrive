"""Command for loading previous runs of Gen."""

from jupiter.cli.command.rendering import (
    boolean_to_rich_text,
    date_with_label_to_rich_text,
    entity_id_to_rich_text,
    entity_summary_snippet_to_rich_text,
    entity_tag_to_rich_text,
    period_to_rich_text,
    sync_target_to_rich_text,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.common.entity_summary import EntitySummary
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.gen.use_case.load_runs import (
    GenLoadRunsResult,
    GenLoadRunsUseCase,
)
from jupiter.framework.base.entity_id import EntityId
from rich.console import Console
from rich.text import Text
from rich.tree import Tree


class GenShow(JupiterLoggedInReadonlyCommand[GenLoadRunsUseCase, GenLoadRunsResult]):
    """Command for loading previous runs of task generation."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: GenLoadRunsResult,
    ) -> None:
        rich_tree = Tree("🗑  Task Generation", guide_style="bold bright_blue")

        for entry in result.entries:
            entry_text = Text("Run from ")
            entry_text.append(entry.source)
            entry_text.append(
                f" on {entry.created_time.as_date()} with {len(entry.entity_created_records)} entities created, "
            )
            entry_text.append(f"{len(entry.entity_updated_records)} entities updated, ")
            entry_text.append(
                f"and {len(entry.entity_removed_records)} entities removed"
            )

            entry_tree = rich_tree.add(entry_text)

            entry_tree.add(
                boolean_to_rich_text(
                    entry.gen_even_if_not_modified, "Generate even if not modified"
                )
            )

            entry_tree.add(date_with_label_to_rich_text(entry.today, "Generate for"))

            gen_targets_text = Text("Gen targets:")
            for gen_target in entry.gen_targets:
                gen_targets_text.append(" ")
                gen_targets_text.append(sync_target_to_rich_text(gen_target))
            entry_tree.add(gen_targets_text)

            period_text = Text("Period:")
            if entry.period is not None:
                for period in entry.period:
                    period_text.append(" ")
                    period_text.append(period_to_rich_text(period))
            else:
                period_text.append(" All")
            entry_tree.add(period_text)

            for label, ref_ids in (
                ("aspect", entry.filter_aspect_ref_ids),
                ("habit", entry.filter_habit_ref_ids),
                ("chore", entry.filter_chore_ref_ids),
                ("metric", entry.filter_metric_ref_ids),
                ("person", entry.filter_person_ref_ids),
                ("Slack task", entry.filter_slack_task_ref_ids),
                ("email task", entry.filter_email_task_ref_ids),
            ):
                entry_tree.add(_ref_ids_text(f"Filter {label} ref ids:", ref_ids))

            for label, records in (
                ("Created", entry.entity_created_records),
                ("Updated", entry.entity_updated_records),
                ("Removed", entry.entity_removed_records),
            ):
                if records:
                    records_tree = entry_tree.add(f"{label} entities:")
                    for record in records:
                        records_tree.add(_record_text(record))

        console.print(rich_tree)


def _ref_ids_text(label: str, ref_ids: list[EntityId] | None) -> Text:
    """The ids a run was filtered to, or all when it was not."""
    text = Text(label)
    if ref_ids is None:
        return text.append(" All")
    for ref_id in ref_ids:
        text.append(" ")
        text.append(entity_id_to_rich_text(ref_id))
    return text


def _record_text(record: EntitySummary) -> Text:
    """An entity a run made, changed or removed: its kind, its id and its name."""
    text = entity_tag_to_rich_text(record.entity_tag)
    text.append(" ")
    text.append(entity_id_to_rich_text(record.ref_id))
    text.append(" ")
    text.append(entity_summary_snippet_to_rich_text(str(record.name)))
    return text

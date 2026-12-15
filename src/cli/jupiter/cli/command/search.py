"""Command for free form searching across all of jupiter."""

from typing import cast

from jupiter.cli.command.rendering import (
    entity_id_to_rich_text,
    entity_summary_snippet_to_rich_text,
    entity_tag_to_rich_text,
)
from jupiter.cli.config import JupiterLoggedInReadonlyCommand
from jupiter.core.common.sub.search.use_case.search import SearchResult, SearchUseCase
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.framework.base.timestamp import Timestamp
from rich.console import Console
from rich.text import Text
from rich.tree import Tree


class Search(JupiterLoggedInReadonlyCommand[SearchUseCase, SearchResult]):
    """Command for free form searching across all of jupiter."""

    def _render_result(
        self,
        console: Console,
        context: JupiterLoggedInReadonlyContext,
        result: SearchResult,
    ) -> None:
        result_page_text = Text(
            f"🚀 Showing {len(result.matches)} matches on this page of {result.total_match_count} total:"
        )

        rich_tree = Tree(result_page_text, guide_style="bold bright_blue")

        for match in result.matches:
            match_text = Text("")
            match_text.append(entity_tag_to_rich_text(match.summary.entity_tag))
            match_text.append(entity_id_to_rich_text(match.summary.ref_id))
            match_text.append(" ")

            match_text.append(entity_summary_snippet_to_rich_text(match.name_snippet))
            if len(match.note_snippet) > 0:
                match_text.append(" — ")
                match_text.append(
                    entity_summary_snippet_to_rich_text(match.note_snippet)
                )

            if not match.summary.archived:
                modified_time_str = f"""Modified {(
                    match.summary.last_modified_time.value.diff_for_humans(
                        result.search_time.to_timestamp_at_end_of_day().value
                    )
                )}"""
            else:
                modified_time_str = f"""Archived {(cast(Timestamp, match.summary.archived_time).value.diff_for_humans(
                    result.search_time.to_timestamp_at_end_of_day().value
                ))}"""

            match_text.append(" [")
            match_text.append(modified_time_str)
            match_text.append("]")

            if match.summary.archived:
                match_text.stylize("gray62")

            rich_tree.add(match_text)

        console.print(rich_tree)

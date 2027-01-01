"""Tests for the MCP tools for notes."""

from jupiter_webapi_client.models.named_entity_tag import NamedEntityTag

from itests.mcp.conftest import McpSession


def test_mcp_note_takes_blocks_of_content(mcp_session: McpSession) -> None:
    habit = mcp_session.call(
        "create-habit",
        name="Stretch",
        period="daily",
        is_key=False,
        eisen="regular",
        difficulty="easy",
    )["new_habit"]

    note = mcp_session.call(
        "create-note",
        owner=f"{NamedEntityTag.HABIT.value}:std:{habit['ref_id']}",
        content=[
            {"correlation_id": "1", "kind": "paragraph", "text": "Every morning"},
            {
                "correlation_id": "2",
                "kind": "bulleted-list",
                "items": [{"text": "Neck", "items": []}],
            },
        ],
    )["new_note"]

    assert [it["kind"] for it in note["content"]] == ["paragraph", "bulleted-list"]

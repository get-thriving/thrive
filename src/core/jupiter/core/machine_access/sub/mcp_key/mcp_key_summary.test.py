"""Tests for the summary of an MCP key."""

from jupiter.core.machine_access.sub.mcp_key.mcp_key_summary import MCPKeySummary
from jupiter.core.machine_access.sub.mcp_key.name import MCPKeyName
from jupiter.framework.base.entity_id import EntityId


def test_a_summary_shows_the_key_without_its_secret() -> None:
    """Only its last four characters."""
    summary = MCPKeySummary(
        ref_id=EntityId("1"),
        name=MCPKeyName("Laptop"),
        last_four_digits="cdef",
        archived=False,
    )

    assert (summary.name, summary.last_four_digits) == (MCPKeyName("Laptop"), "cdef")

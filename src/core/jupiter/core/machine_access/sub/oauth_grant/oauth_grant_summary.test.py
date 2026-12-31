"""Tests for the summary of an OAuth grant."""

from jupiter.core.common.system_url import SystemUrl
from jupiter.core.machine_access.sub.oauth_grant.client_id import OAuthClientId
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_status import (
    OAuthGrantStatus,
)
from jupiter.core.machine_access.sub.oauth_grant.oauth_grant_summary import (
    OAuthGrantSummary,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp


def test_a_summary_says_which_app_holds_what() -> None:
    """Without any of its secrets."""
    created = Timestamp.from_components(2026, 6, 15, 9, 0)
    summary = OAuthGrantSummary(
        ref_id=EntityId("1"),
        client_id=OAuthClientId("https://claude.ai/oauth/client-metadata.json"),
        redirect_uri=SystemUrl("https://claude.ai/api/mcp/auth_callback"),
        status=OAuthGrantStatus.ACTIVE,
        created_time=created,
        refresh_issued_time=None,
        expires_time=None,
        archived=False,
    )

    assert summary.status is OAuthGrantStatus.ACTIVE
    assert summary.created_time == created

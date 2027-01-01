"""Tests for the MCP tools for initiatives."""

from collections.abc import Iterator

import pytest
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)

from itests.mcp.conftest import McpSession, McpToolError


@pytest.fixture(autouse=True, scope="module")
def _enable_initiatives_feature(
    logged_in_client: AuthenticatedClient,
) -> Iterator[None]:
    def set_feature(value: bool) -> None:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(
                feature=WorkspaceFeature.INITIATIVES, value=value
            ),
        )

    try:
        set_feature(True)
        yield
    finally:
        set_feature(False)


def _create(session: McpSession, name: str) -> str:
    result = session.call(
        "create-initiative",
        name=name,
        is_key=False,
        start_date="2027-01",
        end_date="2027-Q4",
    )
    ref_id: str = result["new_initiative"]["ref_id"]
    return ref_id


def _create_gym(session: McpSession) -> str:
    result = session.call(
        "create-habit",
        name="Go to the gym",
        period="weekly",
        is_key=False,
        eisen="regular",
        difficulty="medium",
    )
    ref_id: str = result["new_habit"]["ref_id"]
    return ref_id


def test_mcp_initiative_from_start_to_finish(mcp_session: McpSession) -> None:
    initiative = _create(mcp_session, "Health as a focus")
    gym = _create_gym(mcp_session)

    # A habit that gets better and better at it.
    measure = mcp_session.call(
        "create-initiative-measure",
        initiative_ref_id=initiative,
        subject=f"Habit:std:{gym}",
        target={
            "kind": "share",
            "checkpoints": [
                {"value": 50, "date": "2027-03-01"},
                {"value": 75, "date": "2027-06-01"},
                {"value": 90},
            ],
        },
    )["new_measure"]
    assert measure["role"] == "effort"

    loaded = mcp_session.call("load-initiative", ref_id=initiative)
    (entry,) = loaded["measures"]
    assert [it["value"] for it in entry["measure"]["target"]["checkpoints"]] == [
        50,
        75,
        90,
    ]
    assert entry["progress"]["state"]

    updated = mcp_session.call(
        "update-initiative-measure",
        ref_id=measure["ref_id"],
        target={"kind": "times", "checkpoints": [{"value": 20}]},
    )["updated_measure"]
    assert updated["role"] == "effort"
    assert updated["target"]["kind"] == "times"

    found = mcp_session.call(
        "find-initiatives-for-subject", subject=f"Habit:std:{gym}"
    )["entries"]
    assert [it["initiative"]["ref_id"] for it in found] == [initiative]

    mcp_session.call("update-initiative", ref_id=initiative, status="finished")
    finished = mcp_session.call("find-initiatives", filter_statuses=["finished"])
    assert [it["initiative"]["ref_id"] for it in finished["entries"]] == [initiative]

    mcp_session.call("remove-initiative-measure", ref_id=measure["ref_id"])
    assert mcp_session.call("load-initiative", ref_id=initiative)["measures"] == []
    # What it was of is left as it was.
    assert mcp_session.call("load-habit", ref_id=gym)["habit"]["ref_id"] == gym

    mcp_session.call("archive-initiative", ref_id=initiative)
    assert mcp_session.call("find-initiatives")["entries"] == []


def test_mcp_initiative_target_says_how_to_make_one(mcp_session: McpSession) -> None:
    schema = mcp_session.tools()["create-initiative-measure"]["inputSchema"]

    assert {
        it["$ref"].rsplit("/", 1)[-1] for it in schema["properties"]["target"]["anyOf"]
    } == {
        "InitiativeBigPlanTarget",
        "InitiativeMetricTarget",
        "InitiativeShareTarget",
        "InitiativeSmartListTarget",
        "InitiativeTimesTarget",
    }


def test_mcp_initiative_target_that_does_not_fit_is_refused(
    mcp_session: McpSession,
) -> None:
    initiative = _create(mcp_session, "Health as a focus")
    gym = _create_gym(mcp_session)

    with pytest.raises(McpToolError):
        mcp_session.call(
            "create-initiative-measure",
            initiative_ref_id=initiative,
            subject=f"Habit:std:{gym}",
            target={
                "kind": "metric",
                "side": "at-most",
                "checkpoints": [{"value": 85}],
            },
        )

    assert mcp_session.call("load-initiative", ref_id=initiative)["measures"] == []

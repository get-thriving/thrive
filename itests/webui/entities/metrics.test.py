"""Tests about metrics."""

import re
from collections.abc import Iterator

import pytest
from jupiter_webapi_client.api.application.invite_users_to_entity import (
    sync_detailed as invite_users_to_entity_sync,
)
from jupiter_webapi_client.api.metrics.metric_create import (
    sync_detailed as metric_create_sync,
)
from jupiter_webapi_client.api.metrics.metric_entry_create import (
    sync_detailed as metric_entry_create_sync,
)
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.access_level import AccessLevel
from jupiter_webapi_client.models.difficulty import Difficulty
from jupiter_webapi_client.models.eisen import Eisen
from jupiter_webapi_client.models.invite_users_to_entity_args import (
    InviteUsersToEntityArgs,
)
from jupiter_webapi_client.models.metric import Metric
from jupiter_webapi_client.models.metric_create_args import MetricCreateArgs
from jupiter_webapi_client.models.metric_create_result import MetricCreateResult
from jupiter_webapi_client.models.metric_direction import MetricDirection
from jupiter_webapi_client.models.metric_entry import MetricEntry
from jupiter_webapi_client.models.metric_entry_create_args import MetricEntryCreateArgs
from jupiter_webapi_client.models.metric_entry_create_result import (
    MetricEntryCreateResult,
)
from jupiter_webapi_client.models.metric_unit import MetricUnit
from jupiter_webapi_client.models.named_entity_tag import NamedEntityTag
from jupiter_webapi_client.models.recurring_task_period import RecurringTaskPeriod
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)
from playwright.sync_api import Locator, Page, expect

from itests.helpers import (
    click_entity_archive,
    edit_inline_row_and_wait_for_save,
    expect_entity_archive_disabled,
    get_parsed_from_response,
    open_branch_publish_panel,
    open_leaf_publish_panel,
)
from itests.webui.entities.conftest import AnotherUserAndWorkspace

_ACCESS_DENIED_LABEL = "You do not have the right access for this entity"


@pytest.fixture(autouse=True, scope="module")
def _enable_metrics_feature(logged_in_client: AuthenticatedClient):
    try:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.METRICS, value=True),
        )
        yield
    finally:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.METRICS, value=False),
        )


@pytest.fixture(autouse=True, scope="module")
def create_metric(logged_in_client: AuthenticatedClient):
    def _create_metric(
        name: str,
        is_key: bool = False,
        icon: str | None = None,
        metric_unit: MetricUnit | None = None,
        collection_period: RecurringTaskPeriod | None = None,
        collection_eisen: Eisen | None = None,
        collection_difficulty: Difficulty | None = None,
    ) -> Metric:
        result = metric_create_sync(
            client=logged_in_client,
            body=MetricCreateArgs(
                name=name,
                is_key=is_key,
                icon=icon,
                metric_unit=metric_unit,
                metric_direction=MetricDirection.UP_IS_GOOD,
                collection_period=collection_period,
                collection_eisen=collection_eisen,
                collection_difficulty=collection_difficulty,
            ),
        )
        return get_parsed_from_response(MetricCreateResult, result).new_metric

    return _create_metric


@pytest.fixture(autouse=True, scope="module")
def create_metric_entry(logged_in_client: AuthenticatedClient):
    def _create_metric_entry(
        metric_ref_id: str,
        value: float,
        collection_time: str | None = None,
    ) -> MetricEntry:
        result = metric_entry_create_sync(
            client=logged_in_client,
            body=MetricEntryCreateArgs(
                metric_ref_id=metric_ref_id,
                value=value,
                collection_time=collection_time,
            ),
        )
        return get_parsed_from_response(
            MetricEntryCreateResult, result
        ).new_metric_entry

    return _create_metric_entry


@pytest.fixture()
def another_user_with_metrics_enabled(
    webapi_url: str,
    another_user_and_workspace: AnotherUserAndWorkspace,
) -> Iterator[AnotherUserAndWorkspace]:
    def make_client() -> AuthenticatedClient:
        return AuthenticatedClient(
            base_url=webapi_url,
            token=another_user_and_workspace.init_result.auth_token_ext,
        )

    try:
        workspace_set_feature_sync(
            client=make_client(),
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.METRICS, value=True),
        )
        yield another_user_and_workspace
    finally:
        workspace_set_feature_sync(
            client=make_client(),
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.METRICS, value=False),
        )


def test_webui_metric_view_nothing(page: Page) -> None:
    page.goto("/app/workspace/apps/metrics")

    expect(page.locator("#trunk-panel")).to_contain_text("There are no metrics to show")


def test_webui_metric_view_all(page: Page, create_metric) -> None:
    metric1 = create_metric("Metric 1")
    metric2 = create_metric("Metric 2", True, "📊", MetricUnit.COUNT)
    metric3 = create_metric(
        "Metric 3",
        False,
        "💰",
        MetricUnit.MONEY,
        RecurringTaskPeriod.DAILY,
        Eisen.IMPORTANT,
        Difficulty.MEDIUM,
    )

    page.goto("/app/workspace/apps/metrics")

    expect(page.locator(f"#metric-{metric1.ref_id}")).to_contain_text("Metric 1")
    expect(page.locator(f"#metric-{metric2.ref_id}")).to_contain_text("Metric 2")
    expect(page.locator(f"#metric-{metric3.ref_id}")).to_contain_text("Metric 3")


def test_webui_metric_view_all_opens_a_metric(page: Page, create_metric) -> None:
    metric = create_metric("Metric 1")

    page.goto("/app/workspace/apps/metrics")

    page.wait_for_url(re.compile(rf"/app/workspace/apps/metrics/{metric.ref_id}$"))
    expect(page.locator("#branch-panel")).to_be_visible()
    expect(page.locator(f"#metric-{metric.ref_id}")).to_contain_text("Metric 1")


def test_webui_metric_view_one_nothing(page: Page, create_metric) -> None:
    metric = create_metric("Metric 1")
    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}")

    expect(page.locator("#branch-panel")).to_contain_text(
        "There are no metric entries to show"
    )


def test_webui_metric_view_one_entries(
    page: Page, create_metric, create_metric_entry
) -> None:
    metric = create_metric("Metric 1", metric_unit=MetricUnit.COUNT)
    metric_entry1 = create_metric_entry(metric.ref_id, 10.5)
    metric_entry2 = create_metric_entry(metric.ref_id, 25.0, "2024-01-15")

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}")
    page.wait_for_selector("#branch-panel")
    expect(page.locator(f"#metric-entry-{metric_entry1.ref_id}")).to_contain_text("10")
    expect(page.locator(f"#metric-entry-{metric_entry2.ref_id}")).to_contain_text("25")


def test_webui_metric_entry_publish_and_view_public(
    page: Page, create_metric, create_metric_entry
) -> None:
    metric = create_metric("Publish Metric", metric_unit=MetricUnit.COUNT)
    entry = create_metric_entry(metric.ref_id, 25.0, "2024-01-15")
    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/entries/{entry.ref_id}")
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "MetricEntry-publish")
    page.locator("button[id='MetricEntry-publish-create']").click()
    page.wait_for_url(
        re.compile(
            rf"/app/workspace/apps/metrics/{metric.ref_id}/entries/{entry.ref_id}"
        )
    )
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "MetricEntry-publish")
    expect(page.locator("#MetricEntry-publish")).to_contain_text("draft")

    page.locator("button[id='MetricEntry-publish-toggle-status']").click()
    page.wait_for_url(
        re.compile(
            rf"/app/workspace/apps/metrics/{metric.ref_id}/entries/{entry.ref_id}"
        )
    )
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "MetricEntry-publish")
    expect(page.locator("#MetricEntry-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    assert "/publish/" in public_url

    page.goto(public_url)
    page.wait_for_url(re.compile(r"/publish/metric/entry/"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="collectionTime"]')).to_have_value("2024-01-15")
    expect(page.locator('input[name="value"]')).to_have_value("25")


def test_webui_metric_publish_and_view_public(
    page: Page, create_metric, create_metric_entry
) -> None:
    metric = create_metric("Published Metric", metric_unit=MetricUnit.COUNT)
    entry = create_metric_entry(metric.ref_id, 25.0, "2024-01-15")
    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}")
    page.wait_for_selector("#branch-panel")

    open_branch_publish_panel(page, "Metric-publish")
    page.locator("button[id='Metric-publish-create']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/metrics/{metric.ref_id}"))
    page.wait_for_selector("#branch-panel")

    open_branch_publish_panel(page, "Metric-publish")
    expect(page.locator("#Metric-publish")).to_contain_text("draft")

    page.locator("button[id='Metric-publish-toggle-status']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/metrics/{metric.ref_id}"))
    page.wait_for_selector("#branch-panel")

    open_branch_publish_panel(page, "Metric-publish")
    expect(page.locator("#Metric-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    assert "/publish/" in public_url

    page.goto(public_url)
    page.wait_for_url(re.compile(r"/publish/metric/"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator(f"#metric-entry-{entry.ref_id}")).to_contain_text("25")


def test_webui_metric_entry_view_public(
    page: Page, create_metric, create_metric_entry
) -> None:
    metric = create_metric("Published Metric For Entry", metric_unit=MetricUnit.COUNT)
    entry = create_metric_entry(metric.ref_id, 42.0, "2024-02-01")
    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}")
    page.wait_for_selector("#branch-panel")

    open_branch_publish_panel(page, "Metric-publish")
    page.locator("button[id='Metric-publish-create']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/metrics/{metric.ref_id}"))
    page.wait_for_selector("#branch-panel")

    open_branch_publish_panel(page, "Metric-publish")
    page.locator("button[id='Metric-publish-toggle-status']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/metrics/{metric.ref_id}"))
    page.wait_for_selector("#branch-panel")

    # Wait until the activation has actually committed (the panel reflects the
    # active status) before navigating to the public URL. Otherwise the guest
    # load can race the activation and 404, since publishEntityLoadByExternalId
    # only serves active entities.
    open_branch_publish_panel(page, "Metric-publish")
    expect(page.locator("#Metric-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    page.goto(public_url)
    page.wait_for_url(re.compile(r"/publish/metric/"))

    page.locator(f"#metric-entry-{entry.ref_id}").click()
    page.wait_for_url(re.compile(rf"/publish/metric/[^/]+/{entry.ref_id}"))
    page.wait_for_selector("#leaflet-panel")

    expect(page.locator('input[name="collectionTime"]')).to_have_value("2024-02-01")
    expect(page.locator('input[name="value"]')).to_have_value("42")


@pytest.fixture()
def grant_metric_access(
    logged_in_client: AuthenticatedClient,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
):
    def _grant(metric: Metric, access_level: AccessLevel) -> None:
        response = invite_users_to_entity_sync(
            client=logged_in_client,
            body=InviteUsersToEntityArgs(
                entity_type=NamedEntityTag.METRIC,
                entity_ref_id=metric.ref_id,
                user_ref_ids=[
                    another_user_with_metrics_enabled.init_result.new_user.ref_id
                ],
                access_level=access_level,
            ),
        )
        assert response.status_code == 200

    return _grant


def _login_as_other_user(page: Page, other_user: AnotherUserAndWorkspace) -> None:
    page.locator("#account-menu").click()
    page.locator("#logout").click()
    page.wait_for_url("/app/lifecycle/login/local/login")

    page.locator('input[name="emailAddress"]').fill(other_user.user.email)
    page.locator('input[name="password"]').fill(other_user.user.password)
    page.locator("#login").locator("button", has_text="Login").click()
    page.wait_for_url("/app/workspace")


def _assert_other_user_cannot_access_metric_webui(
    page: Page,
    *,
    metric: Metric,
) -> None:
    page.goto("/app/workspace/apps/metrics")
    expect(page.locator(f"#metric-{metric.ref_id}")).to_have_count(0)

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}")
    expect(page.locator("body")).to_contain_text(_ACCESS_DENIED_LABEL)


def test_webui_metric_acl_reader_can_read_but_not_update_or_archive(
    page: Page,
    create_metric,
    grant_metric_access,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
) -> None:
    metric = create_metric("Reader ACL Metric")

    _login_as_other_user(page, another_user_with_metrics_enabled)
    _assert_other_user_cannot_access_metric_webui(page, metric=metric)

    grant_metric_access(metric, AccessLevel.READER)

    _login_as_other_user(page, another_user_with_metrics_enabled)

    page.goto("/app/workspace/apps/metrics")
    expect(page.locator("#trunk-panel")).to_contain_text("Reader ACL Metric")

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/details")
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_have_value("Reader ACL Metric")
    expect(page.locator('input[name="name"]')).to_be_disabled()
    # No Save: each row of the inline editor is off (ADR 0029).
    expect(page.locator("[data-inline-row='key'] button").first).to_be_disabled()
    expect_entity_archive_disabled(page, "leaf")


def test_webui_metric_acl_writer_can_read_and_update(
    page: Page,
    create_metric,
    grant_metric_access,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
) -> None:
    metric = create_metric("Writer Update Metric")
    grant_metric_access(metric, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_metrics_enabled)

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/details")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Writer Update Metric")

    def rename(row: Locator) -> None:
        row.locator('input[name="name"]').fill("Updated By Writer")
        row.locator('input[name="name"]').press("Enter")

    # There is no Save: the row saves as it changes, and the page stays.
    edit_inline_row_and_wait_for_save(page, "name", rename)
    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/details")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Updated By Writer")


def test_webui_metric_acl_writer_can_read_and_archive(
    page: Page,
    create_metric,
    grant_metric_access,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
) -> None:
    metric = create_metric("Writer Archive Metric")
    grant_metric_access(metric, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_metrics_enabled)

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/details")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Writer Archive Metric")

    click_entity_archive(page, "leaf")
    page.locator("button[id='leaf-entity-archive-confirm']").click()

    page.wait_for_url(f"/app/workspace/apps/metrics/{metric.ref_id}")

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/details")
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_be_disabled()
    # No Save: each row of the inline editor is off (ADR 0029).
    expect(page.locator("[data-inline-row='key'] button").first).to_be_disabled()


def test_webui_metric_acl_z_denied_without_grant(
    page: Page,
    create_metric,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
) -> None:
    metric = create_metric("ACL Metric")

    _login_as_other_user(page, another_user_with_metrics_enabled)
    _assert_other_user_cannot_access_metric_webui(page, metric=metric)


def test_webui_metric_entry_acl(
    page: Page,
    create_metric,
    create_metric_entry,
    another_user_with_metrics_enabled: AnotherUserAndWorkspace,
) -> None:
    metric = create_metric("ACL Metric")
    entry = create_metric_entry(metric.ref_id, 42.0)
    other_user = another_user_with_metrics_enabled.user

    page.locator("#account-menu").click()
    page.locator("#logout").click()
    page.wait_for_url("/app/lifecycle/login/local/login")

    page.locator('input[name="emailAddress"]').fill(other_user.email)
    page.locator('input[name="password"]').fill(other_user.password)
    page.locator("#login").locator("button", has_text="Login").click()
    page.wait_for_url("/app/workspace")

    page.goto(f"/app/workspace/apps/metrics/{metric.ref_id}/entries/{entry.ref_id}")
    expect(page.locator("body")).to_contain_text(
        "You do not have the right access for this entity"
    )

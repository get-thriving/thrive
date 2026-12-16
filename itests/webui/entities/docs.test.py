"""Tests about docs."""

import re
import uuid
from collections.abc import Callable, Iterator
from typing import cast

import pytest
from jupiter_webapi_client.api.application.get_summaries import (
    sync_detailed as get_summaries_sync,
)
from jupiter_webapi_client.api.application.invite_users_to_entity import (
    sync_detailed as invite_users_to_entity_sync,
)
from jupiter_webapi_client.api.docs.dir_archive import (
    sync_detailed as dir_archive_sync,
)
from jupiter_webapi_client.api.docs.dir_create import (
    sync_detailed as dir_create_sync,
)
from jupiter_webapi_client.api.docs.dir_remove import (
    sync_detailed as dir_remove_sync,
)
from jupiter_webapi_client.api.docs.doc_create import (
    sync_detailed as doc_create_sync,
)
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.access_level import AccessLevel
from jupiter_webapi_client.models.dir_ import Dir
from jupiter_webapi_client.models.dir_archive_args import DirArchiveArgs
from jupiter_webapi_client.models.dir_create_args import DirCreateArgs
from jupiter_webapi_client.models.dir_create_result import DirCreateResult
from jupiter_webapi_client.models.dir_remove_args import DirRemoveArgs
from jupiter_webapi_client.models.doc import Doc
from jupiter_webapi_client.models.doc_create_args import DocCreateArgs
from jupiter_webapi_client.models.doc_create_result import DocCreateResult
from jupiter_webapi_client.models.get_summaries_args import GetSummariesArgs
from jupiter_webapi_client.models.get_summaries_result import GetSummariesResult
from jupiter_webapi_client.models.invite_users_to_entity_args import (
    InviteUsersToEntityArgs,
)
from jupiter_webapi_client.models.named_entity_tag import NamedEntityTag
from jupiter_webapi_client.models.paragraph_block import ParagraphBlock
from jupiter_webapi_client.models.paragraph_block_kind import ParagraphBlockKind
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)
from jupiter_webapi_client.types import Unset
from playwright.sync_api import Page, expect

from itests.helpers import (
    click_entity_archive,
    click_entity_remove,
    expect_entity_archive_disabled,
    get_parsed_from_response,
    open_leaf_publish_panel,
    open_trunk_publish_panel,
    type_editorjs_content_and_wait_for_save,
    wait_for_hydration,
)
from itests.webui.entities.conftest import AnotherUserAndWorkspace


def _choose_dir_autocomplete_option(page: Page, label: str) -> None:
    """Pick a folder from an open MUI autocomplete.

    The field already contains the current folder. Replace that text so the
    filter is the target name, then confirm with Enter. Clicking the option
    misses because MUI replaces the ``<li>`` while highlighting it.
    """
    expect(page.get_by_role("listbox")).to_be_visible(timeout=30000)
    page.keyboard.press("ControlOrMeta+A")
    page.keyboard.type(label)
    expect(page.get_by_role("option").filter(has_text=label).first).to_be_visible(
        timeout=30000
    )
    page.keyboard.press("Enter")


def type_docs_doc_editor_and_wait_for_save(page: Page, body_text: str) -> None:
    """Doc body saves via ``docs/update-action`` after the doc exists."""
    type_editorjs_content_and_wait_for_save(
        page,
        body_text,
        editor_holder=page.get_by_test_id("docs-doc-block-editor").last,
        save_url_substring="docs/update-action",
    )


@pytest.fixture(autouse=True, scope="module")
def _enable_docs_feature(logged_in_client: AuthenticatedClient):
    try:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.DOCS, value=True),
        )
        yield
    finally:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.DOCS, value=False),
        )


@pytest.fixture(scope="module")
def get_root_dir_ref_id(
    logged_in_client: AuthenticatedClient,
) -> Callable[[], str]:
    def _get_root_dir_ref_id() -> str:
        response = get_summaries_sync(
            client=logged_in_client,
            body=GetSummariesArgs(),
        )
        result = get_parsed_from_response(GetSummariesResult, response)
        root_dir = result.root_dir
        if root_dir is None or isinstance(root_dir, Unset):
            raise ValueError("root_dir missing from get_summaries")
        return cast(str, root_dir.ref_id)

    return _get_root_dir_ref_id


@pytest.fixture(scope="module")
def root_dir_ref_id(get_root_dir_ref_id: Callable[[], str]) -> str:
    return get_root_dir_ref_id()


@pytest.fixture(autouse=True, scope="module")
def create_doc(
    logged_in_client: AuthenticatedClient, get_root_dir_ref_id: Callable[[], str]
):
    def _create_doc(
        name: str,
        content: str = "This is a test document.",
        *,
        parent_dir_ref_id: str | None = None,
    ) -> Doc:
        parent = (
            parent_dir_ref_id
            if parent_dir_ref_id is not None
            else get_root_dir_ref_id()
        )
        paragraph_block = ParagraphBlock(
            correlation_id=str(uuid.uuid4()),
            kind=ParagraphBlockKind.PARAGRAPH,
            text=content,
        )

        result = doc_create_sync(
            client=logged_in_client,
            body=DocCreateArgs(
                idempotency_key=str(uuid.uuid4()),
                name=name,
                content=[paragraph_block],
                parent_dir_ref_id=parent,
            ),
        )
        return get_parsed_from_response(DocCreateResult, result).new_doc

    return _create_doc


@pytest.fixture(autouse=True, scope="module")
def create_dir(
    logged_in_client: AuthenticatedClient, get_root_dir_ref_id: Callable[[], str]
):
    def _create_dir(
        name: str,
        *,
        parent_dir_ref_id: str | None = None,
    ) -> Dir:
        parent = (
            parent_dir_ref_id
            if parent_dir_ref_id is not None
            else get_root_dir_ref_id()
        )
        result = dir_create_sync(
            client=logged_in_client,
            body=DirCreateArgs(name=name, parent_dir_ref_id=parent),
        )
        return get_parsed_from_response(DirCreateResult, result).new_dir

    return _create_dir


def _wait_for_folder_without_doc(page: Page, doc: Doc) -> None:
    """Wait for the folder of a doc, which opens another of its docs, if any."""
    page.wait_for_url(
        re.compile(rf".*/docs/{doc.parent_dir_ref_id}(/doc/(?!{doc.ref_id}$)[^/]+)?$")
    )


def test_webui_docs_doc_view_nothing(page: Page) -> None:
    page.goto("/app/workspace/apps/docs/root-redirect")

    expect(page.locator("#trunk-panel")).to_contain_text(
        "There are no folders or docs to show here."
    )


def test_webui_docs_doc_view_all(page: Page, create_doc) -> None:
    doc1 = create_doc("Doc 1", "This is the first test document.")
    doc2 = create_doc("Doc 2", "This is the second test document.")
    doc3 = create_doc("Doc 3", "This is the third test document.")

    page.goto("/app/workspace/apps/docs/root-redirect")

    expect(page.locator(f"#doc-{doc1.ref_id}")).to_contain_text("Doc 1")
    expect(page.locator(f"#doc-{doc2.ref_id}")).to_contain_text("Doc 2")
    expect(page.locator(f"#doc-{doc3.ref_id}")).to_contain_text("Doc 3")


def test_webui_docs_folder_opens_its_first_doc(
    page: Page, create_doc, create_dir
) -> None:
    folder = create_dir("Opened Folder")
    doc_b = create_doc("B Doc", "b", parent_dir_ref_id=folder.ref_id)
    doc_a = create_doc("A Doc", "a", parent_dir_ref_id=folder.ref_id)

    for sort, doc in (("name_asc", doc_a), ("name_desc", doc_b)):
        page.goto(f"/app/workspace/apps/docs/{folder.ref_id}?docs[sort]={sort}")
        page.wait_for_url(
            re.compile(rf".*/docs/{folder.ref_id}/doc/{doc.ref_id}(\?.*)?$")
        )
        page.wait_for_selector("#leaf-panel")


def test_webui_docs_doc_create_write_and_list(page: Page, root_dir_ref_id: str) -> None:
    suffix = uuid.uuid4().hex[:8]
    title = f"UI Doc {suffix}"
    body_text = f"Playwright body {suffix}"

    page.goto("/app/workspace/apps/docs/root-redirect")
    page.locator("#trunk-new-leaf-entity").click()
    page.wait_for_url(re.compile(r".*/doc/new$"))

    with page.expect_response(
        lambda r: r.request.method == "POST" and "docs/create-action" in r.url and r.ok,
        timeout=30_000,
    ):
        page.locator('input[name="name"]').fill(title)

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    page.locator("#trunk-panel-content").get_by_text(title, exact=True).click()
    page.wait_for_url(re.compile(r".*/doc/[^/]+$"))
    page.reload()
    page.wait_for_selector("#leaf-panel")

    type_docs_doc_editor_and_wait_for_save(page, body_text)

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator("#trunk-panel-content")).to_contain_text(title)
    expect(page.locator("#trunk-panel-content")).to_contain_text(body_text)


def test_webui_docs_doc_rename_via_settings(page: Page, create_doc) -> None:
    doc = create_doc("Rename Me", "content")
    new_name = f"Renamed {uuid.uuid4().hex[:8]}"

    page.goto(
        f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}/settings"
    )
    page.locator('#leaf-panel input[name="name"]').nth(1).fill(new_name)
    page.locator("#docs-doc-settings-save").nth(1).click()
    page.wait_for_url(re.compile(rf".*/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}$"))

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}")
    expect(page.locator("#trunk-panel-content")).to_contain_text(new_name)


def test_webui_docs_doc_archive_via_leaf_panel(page: Page, create_doc) -> None:
    doc = create_doc("Archive Me UI", "x")
    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")

    click_entity_archive(page, "leaf")
    page.locator("#leaf-entity-archive-confirm").click()
    _wait_for_folder_without_doc(page, doc)

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}")
    expect(page.locator(f"#doc-{doc.ref_id}")).to_have_count(0)


def test_webui_docs_doc_remove_via_leaf_panel(page: Page, create_doc) -> None:
    doc = create_doc("Remove Me UI", "x")
    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")

    click_entity_archive(page, "leaf")
    page.locator("#leaf-entity-archive-confirm").click()
    _wait_for_folder_without_doc(page, doc)

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    click_entity_remove(page, "leaf")
    page.locator("#leaf-entity-archive-confirm").click()
    _wait_for_folder_without_doc(page, doc)

    page.reload()

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    expect(page.get_by_text("Could not find doc")).to_be_visible()


def test_webui_docs_dir_create_folder_and_see_in_parent(
    page: Page, root_dir_ref_id: str
) -> None:
    name = f"Folder {uuid.uuid4().hex[:8]}"
    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")

    page.locator("a[id='docs-new-folder']").click()
    page.wait_for_url(re.compile(r".*/new$"))
    page.locator('input[name="name"]').fill(name)
    page.locator("button[id='docs-dir-create']").click()

    page.wait_for_url(re.compile(r".*/docs/[^/]+$"))
    match = re.search(r"/docs/([^/]+)$", page.url)
    assert match is not None
    folder_id = match.group(1)

    page.locator("#docs-parent").click()
    page.wait_for_url(re.compile(rf".*/docs/{root_dir_ref_id}(/doc/[^/]+)?$"))
    expect(page.locator(f"#dir-{folder_id}")).to_contain_text(name)


def test_webui_docs_dir_move_folder_via_settings(page: Page, create_dir) -> None:
    parent = create_dir("Parent UI")
    child = create_dir("Child UI")

    page.goto(f"/app/workspace/apps/docs/{child.ref_id}/settings")
    wait_for_hydration(page)
    page.get_by_label("Parent folder", exact=True).click()
    _choose_dir_autocomplete_option(page, "Parent UI")
    page.locator("button[id='docs-dir-settings-save']").click()
    page.wait_for_url(re.compile(rf".*/docs/{child.ref_id}$"))

    page.goto(f"/app/workspace/apps/docs/{parent.ref_id}")
    expect(page.locator(f"#dir-{child.ref_id}")).to_contain_text("Child UI")


def test_webui_docs_doc_move_doc_via_settings(
    page: Page, create_doc, create_dir
) -> None:
    dir_a = create_dir("Move Doc Dir A")
    dir_b = create_dir("Move Doc Dir B")
    doc = create_doc("Move Me Doc", "body", parent_dir_ref_id=dir_a.ref_id)

    page.goto(f"/app/workspace/apps/docs/{dir_a.ref_id}/doc/{doc.ref_id}/settings")
    wait_for_hydration(page)
    page.get_by_label("Folder", exact=True).click()
    _choose_dir_autocomplete_option(page, "Move Doc Dir B")
    page.locator("button[id='docs-doc-settings-save']").click()
    page.wait_for_url(
        re.compile(rf".*/docs/{dir_b.ref_id}/doc/{doc.ref_id}$"),
    )

    page.goto(f"/app/workspace/apps/docs/{dir_b.ref_id}")
    expect(page.locator(f"#doc-{doc.ref_id}")).to_contain_text("Move Me Doc")


def test_webui_docs_dir_rename_via_settings(
    page: Page, create_dir, root_dir_ref_id: str
) -> None:
    d = create_dir("Old Dir Name")
    new_name = f"RenamedDir{uuid.uuid4().hex[:6]}"
    page.goto(f"/app/workspace/apps/docs/{d.ref_id}/settings")
    page.locator('input[name="name"]').fill(new_name)
    page.locator("button[id='docs-dir-settings-save']").click()
    page.wait_for_url(re.compile(rf".*/docs/{d.ref_id}$"))

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator(f"#dir-{d.ref_id}")).to_contain_text(new_name)


def test_webui_docs_dir_archive_nested_reflects_in_browser(
    page: Page,
    logged_in_client: AuthenticatedClient,
    root_dir_ref_id: str,
    create_dir,
    create_doc,
) -> None:
    parent = create_dir("Tree Parent")
    child = create_dir("Tree Child", parent_dir_ref_id=parent.ref_id)
    doc = create_doc("Nested Doc", "in tree", parent_dir_ref_id=child.ref_id)

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator(f"#dir-{parent.ref_id}")).to_contain_text("Tree Parent")

    dir_archive_sync(
        client=logged_in_client,
        body=DirArchiveArgs(ref_id=parent.ref_id),
    )

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator(f"#dir-{parent.ref_id}")).to_have_count(0)
    expect(page.locator(f"#doc-{doc.ref_id}")).to_have_count(0)


def test_webui_docs_dir_remove_nested_reflects_in_browser(
    page: Page,
    logged_in_client: AuthenticatedClient,
    root_dir_ref_id: str,
    create_dir,
    create_doc,
) -> None:
    parent = create_dir("Rm Parent")
    child = create_dir("Rm Child", parent_dir_ref_id=parent.ref_id)
    doc = create_doc("Rm Nested Doc", "gone", parent_dir_ref_id=child.ref_id)

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator(f"#dir-{parent.ref_id}")).to_contain_text("Rm Parent")

    dir_remove_sync(
        client=logged_in_client,
        body=DirRemoveArgs(ref_id=parent.ref_id),
    )

    page.goto(f"/app/workspace/apps/docs/{root_dir_ref_id}")
    expect(page.locator(f"#dir-{parent.ref_id}")).to_have_count(0)
    expect(page.locator(f"#doc-{doc.ref_id}")).to_have_count(0)


def test_webui_doc_publish_and_view_public(page: Page, create_doc) -> None:
    doc = create_doc("Published Doc", "Published doc body")
    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "Doc-publish")
    page.locator("button[id='Doc-publish-create']").click()
    page.wait_for_url(
        re.compile(
            rf"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}"
        )
    )
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "Doc-publish")
    expect(page.locator("#Doc-publish")).to_contain_text("draft")

    page.locator("button[id='Doc-publish-toggle-status']").click()
    page.wait_for_url(
        re.compile(
            rf"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}"
        )
    )
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "Doc-publish")
    expect(page.locator("#Doc-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    assert "/publish/" in public_url

    page.goto(public_url)
    page.wait_for_url(re.compile(r"/publish/doc/doc/"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_have_value("Published Doc")


def test_webui_dir_publish_and_view_public(page: Page, create_dir, create_doc) -> None:
    folder = create_dir("Published Folder")
    doc = create_doc(
        "Nested Published Doc",
        "Nested doc body",
        parent_dir_ref_id=folder.ref_id,
    )

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}")
    page.wait_for_selector("#trunk-panel")

    open_trunk_publish_panel(page, "Dir-publish")
    page.locator("button[id='Dir-publish-create']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/docs/{folder.ref_id}"))
    page.wait_for_selector("#trunk-panel")

    open_trunk_publish_panel(page, "Dir-publish")
    expect(page.locator("#Dir-publish")).to_contain_text("draft")

    page.locator("button[id='Dir-publish-toggle-status']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/docs/{folder.ref_id}"))
    page.wait_for_selector("#trunk-panel")

    # Wait until the activation has actually committed (the panel reflects the
    # active status) before navigating to the public URL. Otherwise the guest
    # load can race the activation and 404, since publishEntityLoadByExternalId
    # only serves active entities.
    open_trunk_publish_panel(page, "Dir-publish")
    expect(page.locator("#Dir-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    assert "/publish/" in public_url

    page.goto(public_url)
    page.wait_for_url(re.compile(rf"/publish/doc/dirtree/[^/]+/{folder.ref_id}$"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator(f"#doc-{doc.ref_id}")).to_contain_text("Nested Published Doc")

    page.locator(f"#doc-{doc.ref_id} a").click()
    page.wait_for_url(
        re.compile(rf"/publish/doc/dirtree/[^/]+/{folder.ref_id}/{doc.ref_id}")
    )
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Nested Published Doc")


@pytest.fixture()
def another_user_with_docs_enabled(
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
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.DOCS, value=True),
        )
        yield another_user_and_workspace
    finally:
        workspace_set_feature_sync(
            client=make_client(),
            body=WorkspaceSetFeatureArgs(feature=WorkspaceFeature.DOCS, value=False),
        )


def _login_as_other_user(page: Page, other_user: AnotherUserAndWorkspace) -> None:
    page.locator("#account-menu").click()
    page.locator("#logout").click()
    page.wait_for_url("/app/lifecycle/login/local/login")

    page.locator('input[name="emailAddress"]').fill(other_user.user.email)
    page.locator('input[name="password"]').fill(other_user.user.password)
    page.locator("#login").locator("button", has_text="Login").click()
    page.wait_for_url("/app/workspace")


_ACCESS_DENIED_LABEL = "You do not have the right access for this entity"


@pytest.fixture()
def grant_doc_access(
    logged_in_client: AuthenticatedClient,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
):
    def _grant(doc: Doc, access_level: AccessLevel) -> None:
        response = invite_users_to_entity_sync(
            client=logged_in_client,
            body=InviteUsersToEntityArgs(
                entity_type=NamedEntityTag.DOC,
                entity_ref_id=doc.ref_id,
                user_ref_ids=[
                    another_user_with_docs_enabled.init_result.new_user.ref_id
                ],
                access_level=access_level,
            ),
        )
        assert response.status_code == 200

    return _grant


@pytest.fixture()
def grant_dir_access(
    logged_in_client: AuthenticatedClient,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
):
    def _grant(directory: Dir, access_level: AccessLevel) -> None:
        response = invite_users_to_entity_sync(
            client=logged_in_client,
            body=InviteUsersToEntityArgs(
                entity_type=NamedEntityTag.DIR,
                entity_ref_id=directory.ref_id,
                user_ref_ids=[
                    another_user_with_docs_enabled.init_result.new_user.ref_id
                ],
                access_level=access_level,
            ),
        )
        assert response.status_code == 200

    return _grant


def _assert_other_user_cannot_access_doc_webui(page: Page, *, doc: Doc) -> None:
    page.goto("/app/workspace/apps/docs/root-redirect")
    expect(page.locator(f"#doc-{doc.ref_id}")).to_have_count(0)

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    expect(page.locator("body")).to_contain_text(_ACCESS_DENIED_LABEL)


def _assert_other_user_cannot_access_dir_webui(page: Page, *, folder: Dir) -> None:
    page.goto("/app/workspace/apps/docs/root-redirect")
    expect(page.locator(f"#dir-{folder.ref_id}")).to_have_count(0)

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}")
    expect(page.locator("body")).to_contain_text(_ACCESS_DENIED_LABEL)


def test_webui_docs_doc_acl_reader_can_read_but_not_update_or_archive(
    page: Page,
    create_doc,
    grant_doc_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    doc = create_doc("Reader ACL Doc", "secret content")

    _login_as_other_user(page, another_user_with_docs_enabled)
    _assert_other_user_cannot_access_doc_webui(page, doc=doc)

    grant_doc_access(doc, AccessLevel.READER)
    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto("/app/workspace/apps/docs/root-redirect")
    page.wait_for_selector("#trunk-panel")
    expect(page.locator("#docs-shared-with-me")).to_be_visible()
    expect(page.locator(f"#doc-{doc.ref_id}")).to_contain_text("Reader ACL Doc")

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('#leaf-panel input[name="name"]')).to_have_value(
        "Reader ACL Doc"
    )
    expect(page.locator('#leaf-panel input[name="name"]')).to_be_disabled()
    expect_entity_archive_disabled(page, "leaf")


def test_webui_docs_shared_section_lists_granted_dirs_and_docs(
    page: Page,
    create_doc,
    create_dir,
    grant_doc_access,
    grant_dir_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    doc = create_doc("Shared Section Doc", "shared body")
    folder = create_dir("Shared Section Folder")

    grant_doc_access(doc, AccessLevel.READER)
    grant_dir_access(folder, AccessLevel.READER)

    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto("/app/workspace/apps/docs/root-redirect")
    page.wait_for_selector("#docs-shared-with-me")
    expect(page.locator("#docs-shared-with-me")).to_contain_text("Shared Section Doc")
    expect(page.locator("#docs-shared-with-me")).to_contain_text(
        "Shared Section Folder"
    )
    expect(page.locator(f"#docs-shared-with-me #doc-{doc.ref_id}")).to_be_visible()
    expect(page.locator(f"#docs-shared-with-me #dir-{folder.ref_id}")).to_be_visible()
    expect(page.locator(f"#docs-shared-with-me #doc-{doc.ref_id}")).to_contain_text(
        "From @"
    )
    expect(page.locator(f"#docs-shared-with-me #dir-{folder.ref_id}")).to_contain_text(
        "From @"
    )

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('#leaf-panel input[name="name"]')).to_have_value(
        "Shared Section Doc"
    )

    page.goto(
        f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}/settings"
    )
    page.wait_for_selector("#leaflet-panel")
    expect(page.locator("#parent_dir_ref_id")).to_be_disabled()
    expect(page.locator("#parent_dir_ref_id")).to_have_value("Folder (no access)")

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}")
    page.wait_for_selector("#trunk-panel")
    expect(page.locator("#trunk-panel")).to_be_visible()
    expect(page.locator("#docs-shared-with-me")).to_have_count(0)


def test_webui_docs_doc_acl_writer_can_read_and_update(
    page: Page,
    create_doc,
    grant_doc_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    doc = create_doc("Writer Update Doc", "content")
    grant_doc_access(doc, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto(
        f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}/settings"
    )
    page.wait_for_selector("#leaflet-panel")
    expect(page.locator('#leaflet-panel input[name="name"]')).to_have_value(
        "Writer Update Doc"
    )

    page.locator('#leaflet-panel input[name="name"]').fill("Updated By Writer")
    page.locator("button[id='docs-doc-settings-save']").click()
    page.wait_for_url(
        re.compile(
            rf"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}$"
        )
    )

    page.goto(
        f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}/settings"
    )
    page.wait_for_selector("#leaflet-panel")
    expect(page.locator('#leaflet-panel input[name="name"]')).to_have_value(
        "Updated By Writer"
    )


def test_webui_docs_doc_acl_writer_can_read_and_archive(
    page: Page,
    create_doc,
    grant_doc_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    doc = create_doc("Writer Archive Doc", "content")
    grant_doc_access(doc, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto(f"/app/workspace/apps/docs/{doc.parent_dir_ref_id}/doc/{doc.ref_id}")
    page.wait_for_selector("#leaf-panel")
    click_entity_archive(page, "leaf")
    page.locator("button[id='leaf-entity-archive-confirm']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/docs/{doc.parent_dir_ref_id}$"))


def test_webui_docs_dir_acl_reader_can_read_but_not_update(
    page: Page,
    create_dir,
    grant_dir_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    folder = create_dir("Reader ACL Folder")

    _login_as_other_user(page, another_user_with_docs_enabled)
    _assert_other_user_cannot_access_dir_webui(page, folder=folder)

    grant_dir_access(folder, AccessLevel.READER)
    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto("/app/workspace/apps/docs/root-redirect")
    page.wait_for_selector("#docs-shared-with-me")
    expect(page.locator(f"#dir-{folder.ref_id}")).to_contain_text("Reader ACL Folder")

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}")
    page.wait_for_selector("#trunk-panel")
    expect(page.locator("#trunk-panel")).to_be_visible()
    expect(page.locator("#docs-shared-with-me")).to_have_count(0)
    expect(page.locator("#docs-own-root")).to_contain_text("My docs")
    # Parent folder is not shared, so ".." must not appear.
    expect(page.locator("#docs-parent")).to_have_count(0)

    page.locator("#docs-own-root a").click()
    page.wait_for_url(re.compile(r"/app/workspace/apps/docs/[^/]+$"))
    expect(page.locator("#docs-shared-with-me")).to_be_visible()

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}/settings")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('#leaf-panel input[name="name"]')).to_have_value(
        "Reader ACL Folder"
    )
    # Settings name uses readOnly (not disabled) for readers.
    expect(page.locator('#leaf-panel input[name="name"]')).to_have_attribute(
        "readonly", ""
    )
    expect(page.locator("button[id='docs-dir-settings-save']")).to_be_disabled()


def test_webui_docs_dir_acl_writer_can_read_and_update(
    page: Page,
    create_dir,
    grant_dir_access,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    folder = create_dir("Writer Update Folder")
    grant_dir_access(folder, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_docs_enabled)

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}/settings")
    page.wait_for_selector("#leaf-panel")
    page.locator('#leaf-panel input[name="name"]').fill("Updated By Writer")
    page.locator("button[id='docs-dir-settings-save']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/docs/{folder.ref_id}$"))

    page.goto(f"/app/workspace/apps/docs/{folder.ref_id}/settings")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('#leaf-panel input[name="name"]')).to_have_value(
        "Updated By Writer"
    )


def test_webui_docs_doc_acl_z_denied_without_grant(
    page: Page,
    create_doc,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    doc = create_doc("ACL Doc", "secret content")
    _login_as_other_user(page, another_user_with_docs_enabled)
    _assert_other_user_cannot_access_doc_webui(page, doc=doc)


def test_webui_docs_dir_acl_z_denied_without_grant(
    page: Page,
    create_dir,
    another_user_with_docs_enabled: AnotherUserAndWorkspace,
) -> None:
    folder = create_dir("ACL Folder")
    _login_as_other_user(page, another_user_with_docs_enabled)
    _assert_other_user_cannot_access_dir_webui(page, folder=folder)

"""Tests about todo tasks."""

import re
from collections.abc import Iterator

import pytest
from jupiter_webapi_client.api.application.init import sync_detailed as init_sync
from jupiter_webapi_client.api.application.invite_users_to_entity import (
    sync_detailed as invite_users_to_entity_sync,
)
from jupiter_webapi_client.api.test_helper.remove_all import (
    sync_detailed as remove_all_sync,
)
from jupiter_webapi_client.api.test_helper.workspace_set_feature import (
    sync_detailed as workspace_set_feature_sync,
)
from jupiter_webapi_client.api.todo.todo_task_create import (
    sync_detailed as todo_task_create_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.access_level import AccessLevel
from jupiter_webapi_client.models.difficulty import Difficulty
from jupiter_webapi_client.models.eisen import Eisen
from jupiter_webapi_client.models.init_args import InitArgs
from jupiter_webapi_client.models.init_result import InitResult
from jupiter_webapi_client.models.invite_users_to_entity_args import (
    InviteUsersToEntityArgs,
)
from jupiter_webapi_client.models.named_entity_tag import NamedEntityTag
from jupiter_webapi_client.models.remove_all_args import RemoveAllArgs
from jupiter_webapi_client.models.todo_task import TodoTask
from jupiter_webapi_client.models.todo_task_create_args import TodoTaskCreateArgs
from jupiter_webapi_client.models.todo_task_create_result import TodoTaskCreateResult
from jupiter_webapi_client.models.user_feature import UserFeature
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature
from jupiter_webapi_client.models.workspace_set_feature_args import (
    WorkspaceSetFeatureArgs,
)
from playwright.sync_api import Locator, Page, expect

from itests.conftest import TestUser
from itests.helpers import (
    click_entity_archive,
    edit_inline_row_and_wait_for_save,
    expect_entity_archive_disabled,
    get_parsed_from_response,
    inline_row,
    open_leaf_publish_panel,
    type_entity_note_editor_and_wait_for_save,
)
from itests.webui.entities.conftest import AnotherUserAndWorkspace

_FAKE_TOKEN = "eyJhbGciOiJub25lIn0.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiYWRtaW4iOnRydWUsImlhdCI6MTczNjI5MjEyNH0."  # nosec
_ACCESS_DENIED_LABEL = "You do not have the right access for this entity"


@pytest.fixture(autouse=True, scope="module")
def _enable_todo_feature(logged_in_client: AuthenticatedClient) -> Iterator[None]:
    try:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(
                feature=WorkspaceFeature.TODO_TASK,
                value=True,
            ),
        )
        yield
    finally:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(
                feature=WorkspaceFeature.TODO_TASK,
                value=False,
            ),
        )


@pytest.fixture(autouse=True, scope="module")
def create_todo(logged_in_client: AuthenticatedClient):
    def _create_todo(
        name: str,
        is_key: bool = False,
        eisen: Eisen = Eisen.REGULAR,
        difficulty: Difficulty = Difficulty.MEDIUM,
        actionable_date: str | None = None,
        due_date: str | None = None,
    ) -> TodoTask:
        result = todo_task_create_sync(
            client=logged_in_client,
            body=TodoTaskCreateArgs(
                name=name,
                is_key=is_key,
                eisen=eisen,
                difficulty=difficulty,
                actionable_date=actionable_date,
                due_date=due_date,
            ),
        )
        return get_parsed_from_response(TodoTaskCreateResult, result).new_todo_task

    return _create_todo


def test_webui_todo_view_nothing(page: Page) -> None:
    page.goto("/app/workspace/apps/todos")

    expect(page.locator("#trunk-panel")).to_contain_text(
        "There are no todo tasks to show"
    )


def test_webui_todo_view_all(page: Page, create_todo) -> None:
    create_todo("Todo 1")
    create_todo("Todo 2", True, Eisen.IMPORTANT, Difficulty.HARD)
    create_todo(
        "Todo 3",
        False,
        Eisen.URGENT,
        Difficulty.EASY,
        "2024-01-01",
        "2024-12-31",
    )

    page.goto("/app/workspace/apps/todos")

    expect(page.locator("#trunk-panel")).to_contain_text("Todo 1")
    expect(page.locator("#trunk-panel")).to_contain_text("Todo 2")
    expect(page.locator("#trunk-panel")).to_contain_text("Todo 3")


def test_webui_todo_create(page: Page) -> None:
    page.goto("/app/workspace/apps/todos")
    page.wait_for_selector("#trunk-panel")
    page.locator("a[id='trunk-new-leaf-entity']").click()
    page.wait_for_selector("#leaf-panel")

    page.locator('input[name="name"]').fill("Created Todo")
    page.locator("button[id='todo-create']").click()

    page.wait_for_url(re.compile(r"/app/workspace/apps/todos/[^/]+$"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_have_value("Created Todo")


def test_webui_todo_create_one_after_another_from_the_keyboard(page: Page) -> None:
    page.goto("/app/workspace/apps/todos/new")
    page.wait_for_selector("#leaf-panel")

    # The name has the focus; ↵ makes the todo and starts the next one.
    page.keyboard.type("First from the keyboard")
    page.keyboard.press("Enter")
    page.wait_for_url(
        re.compile(r"/app/workspace/apps/todos/new\?.*createAnotherNonce=1")
    )
    expect(page.locator('input[name="name"]')).to_have_value("")
    expect(page.locator("#trunk-panel")).to_contain_text("First from the keyboard")

    # ⌘↵ makes it and opens it.
    page.keyboard.type("Second from the keyboard")
    page.keyboard.press("ControlOrMeta+Enter")
    page.wait_for_url(re.compile(r"/app/workspace/apps/todos/[^/?]+$"))
    expect(page.locator('input[name="name"]')).to_have_value("Second from the keyboard")


def test_webui_todo_new_keeps_the_selected_view(page: Page, create_todo) -> None:
    create_todo("A todo for the board")

    # The view is a section filter of the list, in the URL (ADR 0014).
    page.goto("/app/workspace/apps/todos?todos%5Bview%5D=board")
    page.wait_for_selector("#trunk-panel")
    board = page.locator('[data-testid="todo-board-column-todo"]')
    expect(board).to_be_visible()

    # Going to "new" keeps it...
    page.locator("a[id='trunk-new-leaf-entity']").click()
    page.wait_for_selector("#leaf-panel")
    assert "todos%5Bview%5D=board" in page.url
    expect(board).to_be_visible()

    # ...so does creating the todo...
    page.locator('input[name="name"]').fill("Created on the board")
    page.locator("button[id='todo-create']").click()
    page.wait_for_url(re.compile(r"/app/workspace/apps/todos/[^/?]+\?"))
    page.wait_for_selector("#leaf-panel")
    assert "todos%5Bview%5D=board" in page.url
    expect(board).to_be_visible()
    expect(board).to_contain_text("Created on the board")


def test_webui_todo_new_closed_keeps_the_selected_view(page: Page, create_todo) -> None:
    create_todo("A todo for the board")

    page.goto("/app/workspace/apps/todos?todos%5Bview%5D=board")
    page.wait_for_selector("#trunk-panel")
    page.locator("a[id='trunk-new-leaf-entity']").click()
    page.wait_for_selector("#leaf-panel")

    page.locator("#leaf-panel-controls [data-strata-close]").click()
    page.wait_for_url(re.compile(r"/app/workspace/apps/todos\?"))

    assert "todos%5Bview%5D=board" in page.url
    expect(page.locator('[data-testid="todo-board-column-todo"]')).to_be_visible()


def _rename(row: Locator, name: str) -> None:
    row.locator('input[name="name"]').fill(name)
    row.locator('input[name="name"]').press("Enter")


def test_webui_todo_update(page: Page, create_todo) -> None:
    todo = create_todo("Original Todo Name")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    # There is no Save: each row saves as it changes, and the page stays.
    expect(page.locator("button[id='todo-update']")).to_have_count(0)
    edit_inline_row_and_wait_for_save(
        page, "name", lambda row: _rename(row, "Updated Todo Name")
    )
    edit_inline_row_and_wait_for_save(
        page,
        "status",
        lambda row: row.get_by_role("button", name="Start").click(),
    )
    assert page.url.endswith(f"/app/workspace/apps/todos/{todo.ref_id}")
    # The list beside it shows the new name too.
    expect(page.locator("#trunk-panel")).to_contain_text("Updated Todo Name")

    page.reload()
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Updated Todo Name")
    expect(inline_row(page, "status")).to_contain_text("Status · In Progress")
    expect(
        inline_row(page, "status").get_by_role("button", name="Stop")
    ).to_be_visible()


def test_webui_todo_put_off_and_undo(page: Page, create_todo) -> None:
    todo = create_todo("Todo To Put Off")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")
    actionable = inline_row(page, "dates").locator('input[name="actionableDate"]')
    before = actionable.input_value()

    edit_inline_row_and_wait_for_save(
        page, "dates", lambda row: row.get_by_role("button", name="+1w").click()
    )
    expect(actionable).not_to_have_value(before)

    edit_inline_row_and_wait_for_save(
        page, "dates", lambda row: row.get_by_role("button", name="↺ Undo").click()
    )
    page.reload()
    page.wait_for_selector("#leaf-panel")
    expect(actionable).to_have_value(before)


def test_webui_todo_edit_note(page: Page, create_todo) -> None:
    todo = create_todo("Todo With Note")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    page.locator("button[id='todo-create-note']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/todos/{todo.ref_id}"))
    page.reload()
    page.wait_for_selector("#leaf-panel")
    page.wait_for_selector("#entity-block-editor")
    # There is a note now, so there is nothing left to create.
    expect(page.locator("button[id='todo-create-note']")).to_have_count(0)

    type_entity_note_editor_and_wait_for_save(page, "This is a todo note.")

    expect(
        page.locator('#entity-block-editor [contenteditable="true"]').first
    ).to_contain_text("This is a todo note.")

    page.reload()
    page.wait_for_selector("#leaf-panel")
    expect(
        page.locator('#entity-block-editor [contenteditable="true"]').first
    ).to_contain_text("This is a todo note.")


def test_webui_todo_archive(page: Page, create_todo) -> None:
    todo = create_todo("Todo To Archive")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    click_entity_archive(page, "leaf")
    page.locator("button[id='leaf-entity-archive-confirm']").click()

    page.wait_for_url("/app/workspace/apps/todos")

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_be_disabled()
    expect(
        inline_row(page, "status").get_by_role("button", name="Mark Done")
    ).to_be_disabled()
    expect(page.locator("button[id='todo-create-note']")).to_be_disabled()


def test_webui_todo_publish_and_view_public(page: Page, create_todo) -> None:
    todo = create_todo("Published Todo")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "TodoTask-publish")
    page.locator("button[id='TodoTask-publish-create']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/todos/{todo.ref_id}"))
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "TodoTask-publish")
    expect(page.locator("#TodoTask-publish")).to_contain_text("draft")

    page.locator("button[id='TodoTask-publish-toggle-status']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/todos/{todo.ref_id}"))
    page.wait_for_selector("#leaf-panel")

    open_leaf_publish_panel(page, "TodoTask-publish")
    expect(page.locator("#TodoTask-publish")).to_contain_text("active")

    public_url = page.locator('input[name="publicUrl"]').input_value()
    assert "/publish/" in public_url

    page.goto(public_url)
    page.wait_for_url(re.compile(r"/publish/todo-task/"))
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_have_value("Published Todo")


@pytest.fixture(scope="module")
def another_user_with_todos_enabled(
    webapi_url: str,
) -> Iterator[AnotherUserAndWorkspace]:
    other_user = TestUser.new_random()
    guest_client = AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN)

    init_response = init_sync(
        client=guest_client,
        body=InitArgs(
            user_email_address=other_user.email,
            user_name=other_user.name,
            user_timezone="UTC",
            user_feature_flags=[UserFeature.GAMIFICATION],
            auth_password=other_user.password,
            auth_password_repeat=other_user.password,
            user_birthday="12 Sep",
            user_birth_year=1990,
            workspace_name="Other Test Workspace",
            workspace_root_aspect_name="Root Aspect",
            workspace_first_schedule_stream_name="Life",
            workspace_feature_flags=[
                WorkspaceFeature.TODO_TASK,
                WorkspaceFeature.HABITS,
                WorkspaceFeature.DOCS,
            ],
        ),
    )

    if init_response.status_code != 200:
        raise Exception(init_response.content)

    init_result = get_parsed_from_response(InitResult, init_response)
    logged_in_client = AuthenticatedClient(
        base_url=webapi_url,
        token=init_result.auth_token_ext,
    )

    try:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(
                feature=WorkspaceFeature.TODO_TASK,
                value=True,
            ),
        )
        yield AnotherUserAndWorkspace(user=other_user, init_result=init_result)
    finally:
        workspace_set_feature_sync(
            client=logged_in_client,
            body=WorkspaceSetFeatureArgs(
                feature=WorkspaceFeature.TODO_TASK,
                value=False,
            ),
        )
        remove_all_sync(client=logged_in_client, body=RemoveAllArgs())


@pytest.fixture()
def grant_todo_access(
    logged_in_client: AuthenticatedClient,
    another_user_with_todos_enabled: AnotherUserAndWorkspace,
):
    def _grant(todo: TodoTask, access_level: AccessLevel) -> None:
        response = invite_users_to_entity_sync(
            client=logged_in_client,
            body=InviteUsersToEntityArgs(
                entity_type=NamedEntityTag.TODOTASK,
                entity_ref_id=todo.ref_id,
                user_ref_ids=[
                    another_user_with_todos_enabled.init_result.new_user.ref_id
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


def _assert_other_user_cannot_access_todo_webui(
    page: Page,
    *,
    todo: TodoTask,
) -> None:
    page.goto("/app/workspace/apps/todos")
    expect(page.locator("#trunk-panel")).not_to_contain_text(todo.name)

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    expect(page.locator("body")).to_contain_text(_ACCESS_DENIED_LABEL)


def test_webui_todo_acl_reader_can_read_but_not_update_or_archive(
    page: Page,
    create_todo,
    grant_todo_access,
    another_user_with_todos_enabled: AnotherUserAndWorkspace,
) -> None:
    todo = create_todo("Reader ACL Todo")

    _login_as_other_user(page, another_user_with_todos_enabled)
    _assert_other_user_cannot_access_todo_webui(page, todo=todo)

    grant_todo_access(todo, AccessLevel.READER)

    _login_as_other_user(page, another_user_with_todos_enabled)

    page.goto("/app/workspace/apps/todos")
    expect(page.locator("#trunk-panel")).to_contain_text("Reader ACL Todo")

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_have_value("Reader ACL Todo")
    expect(page.locator('input[name="name"]')).to_be_disabled()
    expect(
        inline_row(page, "status").get_by_role("button", name="Mark Done")
    ).to_be_disabled()
    expect_entity_archive_disabled(page, "leaf")


def test_webui_todo_acl_writer_can_read_and_update(
    page: Page,
    create_todo,
    grant_todo_access,
    another_user_with_todos_enabled: AnotherUserAndWorkspace,
) -> None:
    todo = create_todo("Writer Update Todo")
    grant_todo_access(todo, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_todos_enabled)

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Writer Update Todo")

    edit_inline_row_and_wait_for_save(
        page, "name", lambda row: _rename(row, "Updated By Writer")
    )

    page.reload()
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Updated By Writer")


def test_webui_todo_acl_writer_can_read_and_archive(
    page: Page,
    create_todo,
    grant_todo_access,
    another_user_with_todos_enabled: AnotherUserAndWorkspace,
) -> None:
    todo = create_todo("Writer Archive Todo")
    grant_todo_access(todo, AccessLevel.WRITER)

    _login_as_other_user(page, another_user_with_todos_enabled)

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")
    expect(page.locator('input[name="name"]')).to_have_value("Writer Archive Todo")

    click_entity_archive(page, "leaf")
    page.locator("button[id='leaf-entity-archive-confirm']").click()

    page.wait_for_url("/app/workspace/apps/todos")

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    expect(page.locator('input[name="name"]')).to_be_disabled()
    expect(
        inline_row(page, "status").get_by_role("button", name="Mark Done")
    ).to_be_disabled()
    expect(page.locator("button[id='todo-create-note']")).to_be_disabled()


def test_webui_todo_acl_z_denied_without_grant(
    page: Page,
    create_todo,
    another_user_with_todos_enabled: AnotherUserAndWorkspace,
) -> None:
    todo = create_todo("ACL Todo")

    _login_as_other_user(page, another_user_with_todos_enabled)
    _assert_other_user_cannot_access_todo_webui(page, todo=todo)


def test_webui_todo_note_saves_when_the_panel_closes_mid_save(
    page: Page, create_todo
) -> None:
    """Fetchers persist past unmount, so a save in flight still lands."""
    todo = create_todo("Todo Closed Mid Save")
    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#leaf-panel")

    page.locator("button[id='todo-create-note']").click()
    page.wait_for_url(re.compile(rf"/app/workspace/apps/todos/{todo.ref_id}"))
    page.reload()
    page.wait_for_selector("#entity-block-editor")

    editor = page.locator('#entity-block-editor [contenteditable="true"]').first
    editor.click()
    page.keyboard.type("Saved even though the panel went away.")

    # Close the panel right away, without waiting for the save to come back.
    page.locator("#leaf-panel-controls [data-strata-close]").click()
    page.wait_for_url(re.compile(r"/app/workspace/apps/todos$"))

    page.goto(f"/app/workspace/apps/todos/{todo.ref_id}")
    page.wait_for_selector("#entity-block-editor")
    expect(
        page.locator('#entity-block-editor [contenteditable="true"]').first
    ).to_contain_text("Saved even though the panel went away.")

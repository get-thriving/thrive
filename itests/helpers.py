"""Helpers for the tests."""

from collections.abc import Callable
from typing import Literal, Type, TypeVar, cast

from jupiter_webapi_client.api.users.web_ui_settings_reset_key_bindings import (
    sync_detailed as web_ui_settings_reset_key_bindings_sync,
)
from jupiter_webapi_client.api.users.web_ui_settings_update import (
    sync_detailed as web_ui_settings_update_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.color_scheme import ColorScheme
from jupiter_webapi_client.models.web_ui_settings_reset_key_bindings_args import (
    WebUiSettingsResetKeyBindingsArgs,
)
from jupiter_webapi_client.models.web_ui_settings_update_args import (
    WebUiSettingsUpdateArgs,
)
from jupiter_webapi_client.models.web_ui_settings_update_args_color_scheme import (
    WebUiSettingsUpdateArgsColorScheme,
)
from jupiter_webapi_client.models.web_ui_settings_update_args_key_bindings import (
    WebUiSettingsUpdateArgsKeyBindings,
)
from jupiter_webapi_client.models.web_ui_settings_update_args_use_expanded_rail import (
    WebUiSettingsUpdateArgsUseExpandedRail,
)
from jupiter_webapi_client.types import Response
from playwright.sync_api import Locator, Page, expect
from playwright.sync_api import Response as PlaywrightResponse

T = TypeVar("T")
S = TypeVar("S")  # whatever the Response actually contains (may be a union)

DEFAULT_EDITORJS_KEYSTROKE_DELAY_MS = 30
DEFAULT_EDITORJS_SAVE_TIMEOUT_MS = 30_000


def type_editorjs_content_and_wait_for_save(
    page: Page,
    text: str,
    *,
    editor_holder: Locator,
    save_url_substring: str,
    keystroke_delay_ms: int = DEFAULT_EDITORJS_KEYSTROKE_DELAY_MS,
    timeout_ms: int = DEFAULT_EDITORJS_SAVE_TIMEOUT_MS,
) -> None:
    """Drive EditorJS like a user and wait for the Remix save POST.

    Playwright ``fill`` on ``contenteditable`` does not run EditorJS ``onChange``,
    so the app never submits an update.
    """
    editor_holder.wait_for(state="visible", timeout=timeout_ms)
    handle = editor_holder.element_handle()
    if handle is not None:
        # ``data-editor-ready`` is set by ``BlockEditor`` once EditorJS finished
        # initializing, which is when the editable blocks exist.
        editor_holder.page.wait_for_function(
            """(el) =>
                el.dataset.editorReady === "true" ||
                !!el.querySelector("[data-editor-ready='true']")
            """,
            arg=handle,
            timeout=timeout_ms,
        )
    editable = editor_holder.locator('[contenteditable="true"]').first
    editable.wait_for(state="visible", timeout=timeout_ms)
    editable.scroll_into_view_if_needed()
    editable.click()

    def matches_save(resp: PlaywrightResponse) -> bool:
        return (
            resp.request.method == "POST" and save_url_substring in resp.url and resp.ok
        )

    with page.expect_response(matches_save, timeout=timeout_ms):
        page.keyboard.type(text, delay=keystroke_delay_ms)


DEFAULT_FILL_SETTLE_TIMEOUT_MS = 10_000
_FILL_SETTLE_POLL_MS = 100
_FILL_SETTLE_STABLE_POLLS = 3


def wait_for_hydration(
    page: Page, *, timeout_ms: int = DEFAULT_FILL_SETTLE_TIMEOUT_MS
) -> None:
    """Wait until the server-rendered page has hydrated.

    Panels are server-rendered before Remix hydrates, and a click or fill that
    lands before hydration finishes can be lost. The webui root marks
    ``<html data-hydrated>`` from an effect, which only runs once hydration has
    committed; React merely having attached to the document is too early.
    """
    page.wait_for_function(
        "() => document.documentElement.dataset.hydrated === 'true'",
        timeout=timeout_ms,
    )


def fill_after_hydration(
    locator: Locator,
    value: str,
    *,
    timeout_ms: int = DEFAULT_FILL_SETTLE_TIMEOUT_MS,
) -> None:
    """Fill a form field, re-filling it if React hydration wipes the value.

    Panels are server-rendered before Remix hydrates. A fill that lands in that
    window is undone when React attaches and restores the field's
    ``defaultValue``, so the form silently submits the stale value.
    """
    page = locator.page
    wait_for_hydration(page, timeout_ms=timeout_ms)

    locator.fill(value)

    stable_polls = 0
    for _ in range(max(1, timeout_ms // _FILL_SETTLE_POLL_MS)):
        page.wait_for_timeout(_FILL_SETTLE_POLL_MS)
        if locator.input_value() == value:
            stable_polls += 1
            if stable_polls >= _FILL_SETTLE_STABLE_POLLS:
                return
            continue
        locator.fill(value)
        stable_polls = 0

    raise AssertionError(f"Field never kept the value {value!r} after hydration")


def inline_row(page: Page, row: str) -> Locator:
    """A row of an inline editor (ADR 0029), by the name its action knows."""
    return page.locator(f'[data-inline-row="{row}"]')


def edit_inline_row_and_wait_for_save(
    page: Page, row: str, edit: Callable[[Locator], None]
) -> None:
    """Change a row of an inline editor and wait for the save to come back.

    There is no Save to click: a row saves when it changes. Each save that
    comes back saved counts up on the row, so this waits for the next count,
    which a save that is quick cannot slip past.
    """
    # A row saves from React: a change made before the page hydrates is lost.
    wait_for_hydration(page)
    the_row = inline_row(page, row)
    before = int(the_row.get_attribute("data-inline-saved-count") or "0")
    edit(the_row)
    expect(the_row).to_have_attribute("data-inline-saved-count", str(before + 1))


def fill_and_enter(field: Locator, value: str) -> None:
    """Type a value over what a field has and press Enter, which saves its row."""
    field.fill(value)
    field.press("Enter")


def type_entity_note_editor_and_wait_for_save(page: Page, text: str) -> None:
    """``EntityNoteEditor`` submits to ``/app/workspace/core/notes/update``."""
    type_editorjs_content_and_wait_for_save(
        page,
        text,
        editor_holder=page.locator("#entity-block-editor"),
        save_url_substring="core/notes/update",
    )


def open_leaf_publish_panel(page: Page, publish_section_id: str) -> None:
    """Open the publish panel in a leaf entity view."""
    open_entity_publish_panel(page, publish_section_id, "leaf-entity-publish")


def open_branch_publish_panel(page: Page, publish_section_id: str) -> None:
    """Open the publish panel in a branch entity view."""
    open_entity_publish_panel(page, publish_section_id, "branch-entity-publish")


def open_trunk_publish_panel(page: Page, publish_section_id: str) -> None:
    """Open the publish panel in a trunk entity view."""
    open_entity_publish_panel(page, publish_section_id, "trunk-entity-publish")


def open_entity_publish_panel(
    page: Page, publish_section_id: str, publish_button_id: str
) -> None:
    """Open the publish panel of a trunk, branch or leaf (ADR 0021).

    It is a view in a column of its own, opened from the ``⋯`` menu of the
    panel, where it is the entry with the id of the phone's button and
    ``-entry`` after it.
    """
    publish_panel = page.locator(f"#{publish_section_id}")
    if publish_panel.is_visible():
        return

    wait_for_hydration(page)
    panel = publish_button_id.split("-")[0]
    click_column_menu_entry(
        page, f"{panel}-panel-controls", f"{publish_button_id}-entry"
    )
    publish_panel.wait_for(state="visible")


def get_parsed_from_response(clazz: Type[T], response: Response[S]) -> T:
    """Get the parsed response as a specific type."""
    if response.status_code != 200:
        raise ValueError(f"Unexpected status code: {response.status_code}")
    if response.parsed is None:
        raise ValueError("Response parsed is None")
    # Optional safety: ensure it's the expected type at runtime
    if not isinstance(response.parsed, clazz):
        raise TypeError(
            f"Expected {clazz.__name__}, got {type(response.parsed).__name__}"
        )
    return cast(T, response.parsed)


def set_expanded_rail(client: AuthenticatedClient, use_expanded_rail: bool) -> None:
    """Set whether the user has the rail with labels."""
    response = web_ui_settings_update_sync(
        client=client,
        body=WebUiSettingsUpdateArgs(
            color_scheme=WebUiSettingsUpdateArgsColorScheme(should_change=False),
            use_expanded_rail=WebUiSettingsUpdateArgsUseExpandedRail(
                should_change=True, value=use_expanded_rail
            ),
            key_bindings=WebUiSettingsUpdateArgsKeyBindings(should_change=False),
        ),
    )
    assert response.status_code == 200, response.content


def set_color_scheme(client: AuthenticatedClient, color_scheme: ColorScheme) -> None:
    """Set the color scheme the user picked, or that they follow the device."""
    response = web_ui_settings_update_sync(
        client=client,
        body=WebUiSettingsUpdateArgs(
            color_scheme=WebUiSettingsUpdateArgsColorScheme(
                should_change=True, value=color_scheme
            ),
            use_expanded_rail=WebUiSettingsUpdateArgsUseExpandedRail(
                should_change=False
            ),
            key_bindings=WebUiSettingsUpdateArgsKeyBindings(should_change=False),
        ),
    )
    assert response.status_code == 200, response.content


def reset_key_bindings(client: AuthenticatedClient) -> None:
    """Put the keys of the user back to the defaults."""
    response = web_ui_settings_reset_key_bindings_sync(
        client=client,
        body=WebUiSettingsResetKeyBindingsArgs(),
    )
    assert response.status_code == 200, response.content


def open_column_menu(page: Page, header_id: str) -> None:
    """Open the ``⋯`` menu in the header of a column (ADR 0021).

    The menu is only in the header of the focused column, or of the one that
    is alone on the screen, so a test that opens a deeper column's menu has to
    open that column first. A click before the page hydrates is lost.
    """
    wait_for_hydration(page)
    page.locator(f"#{header_id}-menu").click()
    expect(page.locator(f"#{header_id}-menu-list")).to_be_visible()


def click_column_menu_entry(page: Page, header_id: str, entry_id: str) -> None:
    """Choose an entry of the ``⋯`` menu in the header of a column."""
    open_column_menu(page, header_id)
    page.locator(f"li[id='{entry_id}']").click()


def expect_column_menu_entry_disabled(
    page: Page, header_id: str, entry_id: str
) -> None:
    """Check an entry of the ``⋯`` menu is there and disabled, then close it."""
    open_column_menu(page, header_id)
    expect(page.locator(f"li[id='{entry_id}']")).to_have_attribute(
        "aria-disabled", "true"
    )
    page.keyboard.press("Escape")
    expect(page.locator(f"#{header_id}-menu-list")).to_be_hidden()


def click_entity_archive(page: Page, panel: Literal["leaf", "branch"]) -> None:
    """Choose "Archive…" in a panel's ``⋯`` menu.

    This only opens the dialog. The test confirms it with the
    ``<panel>-entity-archive-confirm`` button, as before.
    """
    click_column_menu_entry(page, f"{panel}-panel-controls", f"{panel}-entity-archive")


def click_entity_remove(page: Page, panel: Literal["leaf", "branch"]) -> None:
    """Choose "Delete permanently…" in the ``⋯`` menu of a panel of an archived entity.

    This only opens the dialog, which the test confirms with the same
    ``<panel>-entity-archive-confirm`` button.
    """
    click_column_menu_entry(page, f"{panel}-panel-controls", f"{panel}-entity-remove")


def expect_entity_archive_disabled(
    page: Page, panel: Literal["leaf", "branch"]
) -> None:
    """Check "Archive…" in a panel's ``⋯`` menu is disabled."""
    expect_column_menu_entry_disabled(
        page, f"{panel}-panel-controls", f"{panel}-entity-archive"
    )


def expect_entity_remove_disabled(page: Page, panel: Literal["leaf", "branch"]) -> None:
    """Check "Delete permanently…" in a panel's ``⋯`` menu is disabled."""
    expect_column_menu_entry_disabled(
        page, f"{panel}-panel-controls", f"{panel}-entity-remove"
    )


def log_in(page: Page, email: str, password: str) -> None:
    """Log a user in with the local login, the way a person would."""
    page.goto("/app/lifecycle/login/local/login")

    page.locator('input[name="emailAddress"]').fill(email)
    page.locator('input[name="password"]').fill(password)

    page.locator("#login").locator("button", has_text="Login").click()

    # See the same wait in the other lifecycle tests: the redirect from the
    # login does not carry the cookies unless the test waits for it.
    page.wait_for_url("/app/workspace")

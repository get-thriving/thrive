"""Tests about the admin page: the users of an instance, invites and removal."""

import re

from playwright.sync_api import Page, expect

from itests.conftest import TestUser
from itests.helpers import wait_for_hydration
from itests.webui.admin.conftest import AdminAndMember, log_in_as

_ADMIN = "/app/workspace/admin"
_USERS = "/app/workspace/admin/users"
_LICENSE = "/app/workspace/admin/license"


def test_webui_admin_lists_users(page: Page, admin_and_member: AdminAndMember) -> None:
    """The admin sees every user, and is told which one is them."""
    log_in_as(page, admin_and_member.admin)

    page.locator("#account-menu").click()
    page.locator("#admin").click()
    # The admin pages themselves lead to the first of their places.
    page.wait_for_url(_USERS)
    wait_for_hydration(page)

    users = page.locator("#branch-panel")
    expect(users).to_contain_text(admin_and_member.admin.email)
    expect(users).to_contain_text(admin_and_member.member.email)
    expect(users).to_contain_text("you")
    expect(page.locator("#admin-invite-user")).to_be_visible()
    # The places are in a column of their own, beside the list.
    expect(page.locator("#trunk-panel")).to_contain_text("License")
    expect(page.locator("#trunk-panel")).to_contain_text("Users")


def test_webui_admin_is_in_the_q_menu(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """The menu of apps and pages has the admin pages for an admin, and goes there."""
    log_in_as(page, admin_and_member.admin)
    page.set_viewport_size({"width": 1400, "height": 900})
    page.goto("/app/workspace")
    wait_for_hydration(page)
    page.locator("body").click(position={"x": 5, "y": 5})

    page.keyboard.press("q")
    entry = page.locator("[data-strata-app-menu] [data-strata-app-menu-entry='Admin']")
    expect(entry).to_be_visible()

    page.keyboard.type(
        entry.locator("[data-strata-app-menu-label]").get_attribute(
            "data-strata-app-menu-label"
        )
        or ""
    )
    page.wait_for_url(_USERS)


def test_webui_admin_places(page: Page, admin_and_member: AdminAndMember) -> None:
    """The admin pages lead to their first place, and the others are in the column."""
    log_in_as(page, admin_and_member.admin)

    page.goto(_ADMIN)
    page.wait_for_url(_USERS)
    wait_for_hydration(page)

    page.locator("#trunk-panel").get_by_text("License").click()
    page.wait_for_url(_LICENSE)
    expect(page.locator("#license-status-section")).to_be_visible()

    page.reload()
    wait_for_hydration(page)
    expect(page.locator("#license-status-section")).to_be_visible()

    page.locator("#trunk-panel").get_by_text("Users").click()
    page.wait_for_url(_USERS)
    expect(page.locator("#branch-panel")).to_contain_text(admin_and_member.member.email)


_INVITE_LINK = re.compile(
    r"^https?://.+/app/lifecycle/init/local/create-user-invite\?invite=[0-9a-f-]{36}$"
)


def _create_invite(page: Page, email: str, note: str | None = None) -> str:
    """Invite an address from the Users page, and give the link of the invite."""
    page.goto(_USERS)
    wait_for_hydration(page)

    page.locator("#admin-invite-user").click()
    wait_for_hydration(page)

    page.locator('input[name="emailAddress"]').fill(email)
    if note is not None:
        page.locator('textarea[name="note"]').fill(note)
    page.get_by_role("button", name="Create").click()

    expect(page.locator("#invite-link")).to_have_value(_INVITE_LINK)
    return page.locator("#invite-link").input_value()


def test_webui_admin_invite_link(page: Page, admin_and_member: AdminAndMember) -> None:
    """Inviting someone gives a link to take the invite up, beside the list."""
    log_in_as(page, admin_and_member.admin)
    invitee = TestUser.new_random()

    _create_invite(page, invitee.email, note="Bob from the club")

    # The invite shows what it is, and the list stays on screen beside it.
    expect(page.locator("#leaf-panel")).to_contain_text("Bob from the club")
    expect(page.locator("#leaf-panel")).to_contain_text("Pending")
    expect(page.locator("#branch-panel")).to_contain_text(invitee.email)
    expect(page.locator("#branch-panel")).to_contain_text("Pending")
    expect(page.locator("#branch-panel")).to_contain_text(admin_and_member.member.email)


def test_webui_admin_sign_up_with_invite(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """Someone with the link signs up, which uses the invite up."""
    log_in_as(page, admin_and_member.admin)
    invitee = TestUser.new_random()
    link = _create_invite(page, invitee.email, note="Welcome to the club")

    # A visitor who isn't signed in.
    page.context.clear_cookies()
    page.goto(link)
    expect(page.locator("#invite-invited-by")).to_contain_text(
        admin_and_member.admin.email
    )
    expect(page.locator("#invite-note")).to_contain_text("Welcome to the club")
    expect(page.locator("#invite-problem")).to_have_count(0)

    page.locator('input[name="userName"]').fill(invitee.name)
    page.locator('input[name="authPassword"]').fill(invitee.password)
    page.locator('input[name="authPasswordRepeat"]').fill(invitee.password)
    page.get_by_role("button", name="Create").click()
    page.wait_for_url("**/app/lifecycle/init/create-workspace")

    # The link works once.
    page.context.clear_cookies()
    page.goto(link)
    expect(page.locator("#invite-problem")).to_contain_text("already used")

    page.context.clear_cookies()
    log_in_as(page, admin_and_member.admin)
    page.goto(_USERS)
    expect(page.locator("#branch-panel")).to_contain_text("Used")


def test_webui_admin_revoke_invite(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """A revoked invite stops working."""
    log_in_as(page, admin_and_member.admin)
    invitee = TestUser.new_random()
    link = _create_invite(page, invitee.email)

    page.get_by_role("button", name="Revoke").click()
    expect(page.locator("#admin-invite-revoke-message")).to_contain_text(invitee.email)
    page.locator("#admin-invite-revoke-confirm").click()

    expect(page.locator("#leaf-panel")).to_contain_text("Revoked")
    expect(page.locator("#branch-panel")).to_contain_text("Revoked")

    page.context.clear_cookies()
    page.goto(link)
    expect(page.locator("#invite-problem")).to_contain_text("was revoked")
    expect(page.get_by_role("button", name="Create")).to_have_count(0)


def test_webui_admin_remove_user(page: Page, admin_and_member: AdminAndMember) -> None:
    """Removing a user asks first, then takes them off the list."""
    log_in_as(page, admin_and_member.admin)
    page.goto(_USERS)
    wait_for_hydration(page)

    page.locator("#branch-panel").get_by_text(
        admin_and_member.member.name
    ).first.click()
    wait_for_hydration(page)

    page.get_by_role("button", name="Remove").click()
    expect(page.locator("#admin-user-remove-message")).to_contain_text(
        admin_and_member.member.name
    )
    expect(page.locator("#admin-user-remove-message")).to_contain_text(
        admin_and_member.member.email
    )

    page.locator("#admin-user-remove-confirm").click()
    page.wait_for_url(_USERS)

    expect(page.locator("#branch-panel")).not_to_contain_text(
        admin_and_member.member.email
    )
    expect(page.locator("#branch-panel")).to_contain_text(admin_and_member.admin.email)


def test_webui_admin_promote_user(page: Page, admin_and_member: AdminAndMember) -> None:
    """Making a user an admin asks first, then the user is one."""
    log_in_as(page, admin_and_member.admin)
    page.goto(_USERS)
    wait_for_hydration(page)

    page.locator("#branch-panel").get_by_text(
        admin_and_member.member.name
    ).first.click()
    wait_for_hydration(page)

    page.get_by_role("button", name="Make admin").click()
    expect(page.locator("#admin-user-promote-message")).to_contain_text(
        admin_and_member.member.name
    )

    page.locator("#admin-user-promote-confirm").click()

    # They are an admin now, so there is nothing more to do for them here: not
    # to promote, and not to remove.
    expect(page.get_by_role("button", name="Make admin")).to_have_count(0)
    expect(page.get_by_role("button", name="Remove")).to_have_count(0)
    expect(page.locator("#leaf-panel")).to_contain_text("Admin")


def test_webui_admin_cannot_remove_oneself(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """Your own row has no Remove button, as that is closed from the account page."""
    log_in_as(page, admin_and_member.admin)
    page.goto(_USERS)
    wait_for_hydration(page)

    page.locator("#branch-panel").get_by_text(admin_and_member.admin.name).first.click()
    wait_for_hydration(page)

    expect(page.locator("#admin-user-remove-confirm")).to_have_count(0)
    expect(page.get_by_role("button", name="Remove")).to_have_count(0)
    # They are an admin already.
    expect(page.get_by_role("button", name="Make admin")).to_have_count(0)


def test_webui_admin_is_not_there_for_a_member(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """A standard user has no menu item, and the page refuses them."""
    log_in_as(page, admin_and_member.member)

    page.locator("#account-menu").click()
    expect(page.locator("#logout")).to_be_visible()
    expect(page.locator("#admin")).to_have_count(0)

    page.keyboard.press("Escape")
    page.set_viewport_size({"width": 1400, "height": 900})
    page.locator("body").click(position={"x": 5, "y": 5})
    page.keyboard.press("q")
    expect(page.locator("[data-strata-app-menu]")).to_be_visible()
    expect(
        page.locator("[data-strata-app-menu] [data-strata-app-menu-entry='Admin']")
    ).to_have_count(0)

    page.goto(_USERS)
    wait_for_hydration(page)

    expect(page.locator("#trunk-panel")).to_contain_text(
        "The admin pages are only for the admins of this instance!"
    )
    expect(page.locator("#admin-invite-user")).to_have_count(0)
    expect(page.locator("body")).not_to_contain_text(admin_and_member.admin.email)

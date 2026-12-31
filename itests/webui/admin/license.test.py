"""Tests about the License page of the admin pages: where an instance stands, and uploads.

None of them needs Stripe. A license is a file, and these make it by hand, signed
with the development key that the instance trusts, as the file a buyer is emailed
would be. What happens on the store's side is for the tests that use a Stripe
sandbox (ADR 0024).
"""

import re

from playwright.sync_api import Page, expect

from itests.helpers import wait_for_hydration
from itests.webui.admin.conftest import (
    AdminAndMember,
    LicenseFileMaker,
    log_in_as,
)

_LICENSE = "/app/workspace/admin/license"
_USERS = "/app/workspace/admin/users"
# What the WebAPI says of a file that is not a license, or whose signature is spoilt.
_REFUSED = re.compile(r"not a license|does not check out|is not valid")
_STORE = "/app/public/store/self-hosted"
_MANAGE = "/app/public/store/self-hosted/manage"


def _open_license_page(page: Page, admin_and_member: AdminAndMember) -> None:
    log_in_as(page, admin_and_member.admin)
    page.goto(_LICENSE)
    wait_for_hydration(page)


def _upload(page: Page, path: str) -> None:
    """Choose a file the way a person does, and let the page take it."""
    page.locator("#license-file").set_input_files(path)


def _invite(page: Page, email: str) -> None:
    """Try to invite an address, from the Users page."""
    page.goto(_USERS)
    wait_for_hydration(page)
    page.locator("#admin-invite-user").click()
    wait_for_hydration(page)
    page.locator('input[name="emailAddress"]').fill(email)
    page.get_by_role("button", name="Create").click()


def test_webui_license_starts_in_trial(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """A new instance has the trial every instance starts with, and says so."""
    _open_license_page(page, admin_and_member)

    expect(page.locator("#license-state")).to_have_value("Trial")
    # The admin and the member sit on seats of the trial.
    expect(page.locator("#license-seats")).to_have_value(re.compile(r"^2 of \d+$"))
    expect(page.locator("#license-upload-section")).to_be_visible()
    expect(page.locator("#license-history-section")).to_be_visible()
    expect(page.locator("#license-banner")).to_contain_text("trial")


def test_webui_license_upload_makes_the_instance_licensed(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """A valid file takes the instance from the trial to licensed, with its seats."""
    _open_license_page(page, admin_and_member)
    license_file = make_license_file(seats=7, licensee_name="Acme Garden Club")

    _upload(page, str(license_file))

    expect(page.locator("#license-state")).to_have_value("Licensed")
    expect(page.locator("#license-licensee")).to_have_value("Acme Garden Club")
    expect(page.locator("#license-seats")).to_have_value("2 of 7")
    # The trial's banner is gone: a licensed instance has nothing to say.
    expect(page.locator("#license-banner")).to_have_count(0)
    # The file is in the history, as one that was uploaded.
    history = page.locator("#license-history-section")
    expect(history).to_contain_text("Acme Garden Club")
    expect(history).to_contain_text("7 seats")
    expect(history).to_contain_text("Uploaded")

    # It stays so for whoever looks next.
    page.reload()
    wait_for_hydration(page)
    expect(page.locator("#license-state")).to_have_value("Licensed")


def test_webui_license_upload_shows_in_the_history_and_opens(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """An uploaded license is a card of the history, which leads to its page."""
    _open_license_page(page, admin_and_member)
    _upload(page, str(make_license_file(seats=3, licensee_name="Card Holder")))
    expect(page.locator("#license-state")).to_have_value("Licensed")

    page.locator("#license-history-section").get_by_text("Card Holder").click()

    page.wait_for_url(re.compile(r".*/app/workspace/admin/license/.+"))
    leaf = page.locator("#leaf-panel")
    expect(leaf.locator("#license-licensee")).to_have_value("Card Holder")
    expect(leaf.locator("#license-seats")).to_have_value("3")
    expect(leaf.locator("#license-source")).to_have_value("Uploaded")


def test_webui_license_upload_refuses_what_is_not_a_license(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """A file that is not a signed token is refused, and nothing changes."""
    _open_license_page(page, admin_and_member)
    not_a_license = make_license_file(content="this is not a license", name="junk")

    _upload(page, str(not_a_license))

    expect(page.get_by_role("alert").filter(has_text=_REFUSED)).to_be_visible()
    expect(page.locator("#license-state")).to_have_value("Trial")


def test_webui_license_upload_refuses_a_tampered_license(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """A real license with its signature spoilt does not verify, and is refused."""
    _open_license_page(page, admin_and_member)
    token = make_license_file(licensee_name="Tamperer").read_text().strip()
    # The end of a token is its signature.
    tampered = make_license_file(
        content=token[:-4] + ("AAAA" if not token.endswith("AAAA") else "BBBB"),
        name="tampered",
    )

    _upload(page, str(tampered))

    expect(page.get_by_role("alert").filter(has_text=_REFUSED)).to_be_visible()
    expect(page.locator("#license-state")).to_have_value("Trial")


def test_webui_license_upload_refuses_the_same_file_twice(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """A license that is already in is not put in again: the history keeps one."""
    _open_license_page(page, admin_and_member)
    license_file = make_license_file(licensee_name="Twice")

    _upload(page, str(license_file))
    expect(page.locator("#license-state")).to_have_value("Licensed")

    _upload(page, str(license_file))
    expect(
        page.get_by_role("alert").filter(has_text="already uploaded")
    ).to_be_visible()
    expect(page.locator("#license-history-section").get_by_text("Twice")).to_have_count(
        1
    )


def test_webui_license_seat_limit_stops_invites(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """With every seat taken an admin cannot invite, until a bigger license is in."""
    _open_license_page(page, admin_and_member)
    # The admin and the member take both seats.
    _upload(page, str(make_license_file(seats=2)))
    expect(page.locator("#license-seats")).to_have_value("2 of 2")

    _invite(page, "one-too-many@example.com")
    expect(page.get_by_role("alert").filter(has_text="seats")).to_be_visible()
    expect(page.locator("#invite-link")).to_have_count(0)

    # A license with room makes the same invite work.
    page.goto(_LICENSE)
    wait_for_hydration(page)
    _upload(page, str(make_license_file(seats=3, licensee_name="Roomier")))
    expect(page.locator("#license-seats")).to_have_value("2 of 3")

    _invite(page, "one-too-many@example.com")
    expect(page.locator("#invite-link")).to_have_value(
        re.compile(r"invite=[0-9a-f-]{36}$")
    )


def test_webui_license_buy_and_manage_links_go_to_the_store(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """The page links to the hosted store, to buy and to manage a subscription."""
    _open_license_page(page, admin_and_member)

    expect(page.locator("#license-buy-section")).to_be_visible()
    buy = page.locator("#license-buy-link")
    manage = page.locator("#license-manage-link")
    expect(buy).to_have_attribute("href", re.compile(re.escape(_STORE) + r"$"))
    expect(manage).to_have_attribute("href", re.compile(re.escape(_MANAGE) + r"$"))
    # Both leave the instance, and open somewhere of their own.
    expect(buy).to_have_attribute("target", "_blank")
    expect(manage).to_have_attribute("target", "_blank")
    expect(buy).to_have_attribute("rel", re.compile("noopener"))


def test_webui_license_buy_link_follows_the_licensed_state(
    page: Page, admin_and_member: AdminAndMember, make_license_file: LicenseFileMaker
) -> None:
    """The store link offers to buy until there is a license, and to open after."""
    _open_license_page(page, admin_and_member)
    expect(page.locator("#license-buy-link")).to_have_text("Buy a license")

    _upload(page, str(make_license_file()))

    expect(page.locator("#license-buy-link")).to_have_text("Open the store")


def test_webui_license_page_is_not_for_a_member(
    page: Page, admin_and_member: AdminAndMember
) -> None:
    """Someone who is not an admin does not get the License page's contents."""
    log_in_as(page, admin_and_member.member)

    page.goto(_LICENSE)
    page.wait_for_load_state("load")

    expect(page.locator("#license-status-section")).to_have_count(0)
    expect(page.locator("#license-upload-section")).to_have_count(0)


def test_webui_store_pages_are_not_there_without_a_store(page: Page) -> None:
    """On an instance with no commerce the store's pages are not found.

    The instance of the tests sells nothing (it has no Stripe sandbox), so the
    pages that would are not there, as the WebAPI doesn't offer what is behind
    them.
    """
    for path in (_STORE, _MANAGE, f"{_STORE}/success", f"{_STORE}/license"):
        response = page.goto(path)

        assert response is not None
        assert response.status == 404, f"{path} gave {response.status}"

"""Tests for signing in with Apple, up to Apple's own page and back from it."""

import re
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Page, expect

from itests.helpers import wait_for_hydration
from itests.webui.lifecycle.apple.helpers import (
    APPLE_HOST,
    CALLBACK_PATH,
    LOGIN_PATH,
    PREPARE_PATH,
    READY_PATH,
    start_apple_sign_in,
)


def test_webui_lifecycle_apple_login_page_offers_apple(page: Page) -> None:
    """Anyone not signed in is offered Apple, which leads to the prepare page."""
    page.goto("/app/workspace")
    wait_for_hydration(page)

    link = page.get_by_role("link", name="Apple")
    expect(link).to_be_visible()
    expect(link).to_have_attribute("href", re.compile(rf"^{re.escape(PREPARE_PATH)}"))


def test_webui_lifecycle_apple_prepare_sends_the_browser_to_apple(
    page: Page, webui_url: str
) -> None:
    """The prepare page asks Apple for a code, to be posted back to the ready page."""
    authorisation = start_apple_sign_in(page)

    assert urlparse(authorisation.url).hostname == APPLE_HOST
    assert authorisation.query["client_id"] != ""
    assert authorisation.query["response_type"] == "code"
    # Apple has to post the code, as it sends the name along only that way.
    assert authorisation.query["response_mode"] == "form_post"
    assert set(authorisation.query["scope"].split()) == {"name", "email"}
    # Apple only sends people back to a registered HTTPS domain, which is the
    # hosted one, and not necessarily this instance.
    assert urlparse(authorisation.query["redirect_uri"]).path == READY_PATH
    assert authorisation.state != ""


def test_webui_lifecycle_apple_ready_hands_the_code_back_to_the_instance(
    page: Page, webui_url: str
) -> None:
    """What Apple posts to the ready page is passed on to the callback, as a redirect."""
    authorisation = start_apple_sign_in(page)

    response = page.request.post(
        f"{webui_url}{READY_PATH}",
        form={"state": authorisation.state, "code": "a-code-from-apple"},
        max_redirects=0,
    )

    assert response.status == 303
    location = urlparse(response.headers["location"])
    assert location.path == CALLBACK_PATH
    query = parse_qs(location.query)
    assert query["code"] == ["a-code-from-apple"]
    assert query["state"] == [authorisation.state]


def test_webui_lifecycle_apple_ready_with_an_error_goes_to_the_failure_page(
    page: Page, webui_url: str
) -> None:
    """When Apple says no, the ready page sends the person back to the login."""
    authorisation = start_apple_sign_in(page)

    response = page.request.post(
        f"{webui_url}{READY_PATH}",
        form={"state": authorisation.state, "error": "user_cancelled_authorize"},
        max_redirects=0,
    )

    assert response.status == 303
    assert urlparse(response.headers["location"]).path == LOGIN_PATH


def test_webui_lifecycle_apple_ready_refuses_a_state_it_did_not_make(
    page: Page, webui_url: str
) -> None:
    """Anyone can post to the ready page, so it only follows a state of ours."""
    response = page.request.post(
        f"{webui_url}{READY_PATH}",
        form={"state": "not-a-state", "code": "a-code"},
        max_redirects=0,
    )

    assert response.status == 401


def test_webui_lifecycle_apple_callback_refuses_a_browser_that_never_started(
    page: Page, webui_url: str
) -> None:
    """The callback needs the state cookie of the browser that went to Apple."""
    response = page.request.get(
        f"{webui_url}{CALLBACK_PATH}?state=anything&code=a-code", max_redirects=0
    )

    assert response.status == 401


def test_webui_lifecycle_apple_callback_refuses_another_state(
    page: Page, webui_url: str
) -> None:
    """A state other than the one this browser left with is refused."""
    start_apple_sign_in(page)

    response = page.request.get(
        f"{webui_url}{CALLBACK_PATH}?state=another&code=a-code", max_redirects=0
    )

    assert response.status == 401


def test_webui_lifecycle_apple_cancelled_sign_in_goes_back_to_the_login(
    page: Page,
) -> None:
    """Cancelling on Apple's page lands on the login, and ends that attempt."""
    authorisation = start_apple_sign_in(page)
    callback = f"{CALLBACK_PATH}?state={authorisation.state}"

    page.goto(f"{callback}&error=user_cancelled_authorize")
    page.wait_for_url(f"**{LOGIN_PATH}")

    # The state was used up: the same address no longer works.
    response = page.request.get(callback, max_redirects=0)
    assert response.status == 401

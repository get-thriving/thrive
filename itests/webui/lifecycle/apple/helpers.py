"""Shared helpers for Apple lifecycle WebUI tests.

A real Apple sign-in can't be scripted: it needs an Apple ID with two-factor
authentication, and Apple only sends people back to a registered HTTPS domain,
which is the hosted one and never the instance under test. So these tests stand
in for Apple. They stop at the point where the browser leaves for Apple's site,
and play Apple's part of the way back (a form post to the ready page) by hand.
"""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, urlparse

from playwright.sync_api import Page

APPLE_HOST = "appleid.apple.com"
PREPARE_PATH = "/app/lifecycle/init/apple/prepare"
READY_PATH = "/app/lifecycle/init/apple/ready"
CALLBACK_PATH = "/app/lifecycle/init/apple/create-or-login-user"
LOGIN_PATH = "/app/lifecycle/login/local/login"


@dataclass(frozen=True)
class AppleAuthorisation:
    """What the browser was sent to Apple with."""

    url: str
    query: dict[str, str]

    @property
    def state(self) -> str:
        """The state Apple hands back to the ready page."""
        return self.query["state"]


def stub_apple(page: Page) -> None:
    """Answer for Apple's site, so that a test never leaves for the real one."""
    page.route(
        re.compile(rf"https://{re.escape(APPLE_HOST)}/.*"),
        lambda route: route.fulfill(status=200, body="Apple, stubbed"),
    )


def start_apple_sign_in(page: Page) -> AppleAuthorisation:
    """Open the prepare page, and say where it sent the browser."""
    stub_apple(page)
    with page.expect_request(
        re.compile(rf"https://{re.escape(APPLE_HOST)}/.*")
    ) as request_info:
        page.goto(PREPARE_PATH)
    url = request_info.value.url
    query = {key: values[0] for key, values in parse_qs(urlparse(url).query).items()}
    return AppleAuthorisation(url=url, query=query)

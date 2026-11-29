import pytest
from jupiter_webapi_client.models.init_result import InitResult
from playwright.sync_api import Page, expect

from itests.conftest import TestUser
from itests.helpers import wait_for_hydration


@pytest.fixture(autouse=True)
def new_user(an_earlier_user: TestUser) -> TestUser:
    """The user who closes their account, who is not the instance's first."""
    return TestUser.new_random()


def test_webui_lifecycle_local_close_account(
    page: Page,
    webapi_url: str,
    new_user: TestUser,
    new_user_and_workspace: InitResult,
) -> None:
    page.goto("/app/workspace")

    expect(page.locator("body")).to_contain_text("Login")

    page.locator('input[name="emailAddress"]').fill(new_user.email)
    page.locator('input[name="password"]').fill(new_user.password)

    page.get_by_role("button", name="Login").click()

    # There's some bizzaro interaction that happens between playwright and its
    # messing about with the browser, and Remix and its taking over of the
    # application communication, and especialy the redirects. If there's no wait
    # here then the redirect from "post /login" with cookies will not work!
    page.wait_for_url("/app/workspace")

    page.goto("/app/workspace/account")
    wait_for_hydration(page)

    page.locator("#close-account-initialize").click()
    page.locator("#close-account").click()

    page.wait_for_url("/app/lifecycle/init/local/create-user")

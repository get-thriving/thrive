"""Fixtures for the tests that go through Stripe: a buyer on a hosted instance."""

import os
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import pytest
from jupiter_webapi_client.api.application.close_account import (
    sync_detailed as close_account_sync,
)
from jupiter_webapi_client.api.application.init import sync_detailed as init_sync
from jupiter_webapi_client.api.test_helper.create_test_clock_customer import (
    sync_detailed as create_test_clock_customer_sync,
)
from jupiter_webapi_client.api.test_helper.load_sent_emails import (
    sync_detailed as load_sent_emails_sync,
)
from jupiter_webapi_client.api.test_helper.remove_all import (
    sync_detailed as remove_all_sync,
)
from jupiter_webapi_client.client import AuthenticatedClient
from jupiter_webapi_client.models.close_account_args import CloseAccountArgs
from jupiter_webapi_client.models.create_test_clock_customer_args import (
    CreateTestClockCustomerArgs,
)
from jupiter_webapi_client.models.create_test_clock_customer_result import (
    CreateTestClockCustomerResult,
)
from jupiter_webapi_client.models.init_args import InitArgs
from jupiter_webapi_client.models.init_result import InitResult
from jupiter_webapi_client.models.load_sent_emails_args import LoadSentEmailsArgs
from jupiter_webapi_client.models.load_sent_emails_result import LoadSentEmailsResult
from jupiter_webapi_client.models.remove_all_args import RemoveAllArgs
from jupiter_webapi_client.models.sent_message import SentMessage
from jupiter_webapi_client.models.workspace_feature import WorkspaceFeature

from itests.conftest import _FAKE_TOKEN, TestUser
from itests.helpers import get_parsed_from_response
from itests.webui.commerce.sandbox import StripeSandbox, sandbox_name

_HOSTING = "hosted-global"
_COMMERCE_BACKEND = "stripe"


@pytest.fixture(scope="session", autouse=True)
def _skip_unless_the_instance_sells() -> None:
    """These go through Stripe's own pages, so the instance has to sell.

    That is an instance run as `mise run run:srv --hosting hosted-global
    --stripe ci` (or `dev`), which also has the webhooks service and the
    `stripe listen` that feed it, and `mise test:int` says what the instance is
    (`ITEST_HOSTING` and `ITEST_COMMERCE_BACKEND`). They make real customers and
    subscriptions in the Stripe sandbox, and pay them with test cards.
    """
    hosting = os.getenv("ITEST_HOSTING")
    commerce_backend = os.getenv("ITEST_COMMERCE_BACKEND")
    if hosting != _HOSTING or commerce_backend != _COMMERCE_BACKEND:
        pytest.skip(
            "The Stripe tests need an instance with --hosting "
            f"{_HOSTING} and --stripe (this one is hosting={hosting!r}, "
            f"commerce={commerce_backend!r})"
        )


@dataclass
class HostedBuyer:
    """Someone with an account on the hosted instance, who is about to buy."""

    user: TestUser
    token: str


@pytest.fixture(scope="session")
def stripe_sandbox() -> StripeSandbox:
    """The sandbox the instance sells through, for what only Stripe can do."""
    return StripeSandbox(sandbox_name())


@pytest.fixture()
def hosted_buyer(webapi_url: str) -> Iterator[HostedBuyer]:
    """A new user on the hosted instance, whose account is closed after the test.

    Closing the account ends what the buyer subscribed to in Stripe, so that a
    run doesn't leave subscriptions billing in the sandbox.
    """
    user = TestUser.new_random()
    init_response = init_sync(
        client=AuthenticatedClient(base_url=webapi_url, token=_FAKE_TOKEN),
        body=InitArgs(
            user_email_address=user.email,
            user_name=user.name,
            user_timezone="UTC",
            user_feature_flags=[],
            auth_password=user.password,
            auth_password_repeat=user.password,
            user_birthday="12 Sep",
            user_birth_year=1990,
            workspace_name="Buyer Workspace",
            workspace_root_aspect_name="Root Aspect",
            workspace_first_schedule_stream_name="Life",
            workspace_feature_flags=[WorkspaceFeature.TODO_TASK],
        ),
    )
    if init_response.status_code != 200:
        raise Exception(init_response.content)
    token = get_parsed_from_response(InitResult, init_response).auth_token_ext
    client = AuthenticatedClient(base_url=webapi_url, token=token)

    try:
        yield HostedBuyer(user=user, token=token)
    finally:
        # First, as it is what stops the billing. The rows go with the removal.
        close_account_sync(client=client, body=CloseAccountArgs())
        remove_all_sync(client=client, body=RemoveAllArgs())


@dataclass
class ClockedBuyer(HostedBuyer):
    """A buyer whose time is a test clock's, so that months go by as it is moved."""

    clock_id: str
    stripe_customer_id: str


@pytest.fixture()
def test_clock(stripe_sandbox: StripeSandbox) -> Iterator[str]:
    """A Stripe test clock, deleted after the test with all that lived on it.

    Asked for before the buyer, so that it is deleted after the buyer's account
    is closed, and that has the customer to cancel the subscription of.
    """
    clock_id = stripe_sandbox.new_test_clock()
    try:
        yield clock_id
    finally:
        stripe_sandbox.delete_test_clock(clock_id)


@pytest.fixture()
def clocked_buyer(
    test_clock: str, hosted_buyer: HostedBuyer, webapi_url: str
) -> ClockedBuyer:
    """A new user on the hosted instance, who is a customer on a test clock.

    A customer can only be put on a clock when it is made, so the user becomes
    one now, and Checkout then uses that customer when they buy.
    """
    response = create_test_clock_customer_sync(
        client=AuthenticatedClient(base_url=webapi_url, token=hosted_buyer.token),
        body=CreateTestClockCustomerArgs(test_clock_id=test_clock),
    )
    if response.status_code != 200:
        raise Exception(response.content)
    result = get_parsed_from_response(CreateTestClockCustomerResult, response)
    return ClockedBuyer(
        user=hosted_buyer.user,
        token=hosted_buyer.token,
        clock_id=test_clock,
        stripe_customer_id=str(result.stripe_customer_id),
    )


# How long an email may take to get sent after what made it: the license is
# emailed right after it is issued, by the same webhook.
_EMAIL_TIMEOUT_SECONDS = 60


@dataclass
class Mailbox:
    """What the instance emailed, which an instance with the no-op sender keeps."""

    client: AuthenticatedClient

    def sent_to(self, email: str) -> list[SentMessage]:
        """Everything sent to an address so far, oldest first."""
        response = load_sent_emails_sync(
            client=self.client, body=LoadSentEmailsArgs(email_address=email)
        )
        if response.status_code != 200:
            raise Exception(response.content)
        return get_parsed_from_response(LoadSentEmailsResult, response).messages

    def wait_for(self, email: str, count: int = 1) -> list[SentMessage]:
        """Wait until that many messages have been sent to an address."""
        deadline = time.monotonic() + _EMAIL_TIMEOUT_SECONDS
        while True:
            messages = self.sent_to(email)
            if len(messages) >= count:
                return messages
            if time.monotonic() > deadline:
                raise AssertionError(
                    f"Waited for {count} emails to {email}, and {len(messages)} came"
                )
            time.sleep(2)


@pytest.fixture()
def mailbox(hosted_buyer: HostedBuyer, webapi_url: str) -> Mailbox:
    """The emails of the instance, read as a signed-in user, as the helper asks.

    The buyers of the store have no account to read them with, so it is the one
    of a user the test makes only for this.
    """
    return Mailbox(
        client=AuthenticatedClient(base_url=webapi_url, token=hosted_buyer.token)
    )


@pytest.fixture()
def store_buyer_email(stripe_sandbox: StripeSandbox) -> Iterator[str]:
    """The address of someone who buys in the store, with no account.

    What they buy is a customer and a subscription in the Stripe sandbox that no
    account owns, so they are deleted after the test, which ends the billing.
    """
    email = f"store-{uuid.uuid4()}@example.com"
    try:
        yield email
    finally:
        stripe_sandbox.delete_customers_with_email(email)

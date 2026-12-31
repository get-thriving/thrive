"""The email a buyer of a self-hosted license gets, and the form that sends it again.

The instance has the no-op email sender, which keeps what it was asked to send,
and a test helper reads that back (`Mailbox`), so what is checked is the email
the whole purchase made: to whom, what it says, and the file it has attached,
which has to be the one the success page gave. What is not covered here is a
renewal, which needs a year to go by for a customer the store makes and so
can't have a test clock; the core tests have it.
"""

import re

from playwright.sync_api import Page, expect

from itests.webui.commerce.conftest import Mailbox
from itests.webui.commerce.store_page import (
    ask_for_the_license,
    buy_a_license,
    expect_the_license_to_be_given,
    license_on_the_page,
)

SUBJECT = "Your Thrive license"


def test_webui_commerce_the_buyer_is_emailed_the_license_they_paid_for(
    page: Page, store_buyer_email: str, mailbox: Mailbox
) -> None:
    """One email, to the address Stripe was given, with the same file as the page."""
    buy_a_license(page, store_buyer_email)
    expect_the_license_to_be_given(page)
    file_name, text = license_on_the_page(page)

    [message] = mailbox.wait_for(store_buyer_email)

    assert message.subject == SUBJECT
    [attachment] = message.attachments
    assert attachment.file_name == file_name
    assert attachment.text == text
    # Said in the email, as the buyer has nothing else to go on.
    assert "Admin" in message.html_body
    assert "License" in message.html_body


def test_webui_commerce_what_the_buyer_typed_is_not_taken_for_html_in_the_email(
    page: Page, store_buyer_email: str, mailbox: Mailbox
) -> None:
    """The name on the license comes from a form, and the body of the email is HTML."""
    buy_a_license(page, store_buyer_email, "Ada & <b>Sons</b>")
    expect_the_license_to_be_given(page)

    [message] = mailbox.wait_for(store_buyer_email)

    assert "<b>Sons</b>" not in message.html_body
    assert "Ada &amp; &lt;b&gt;Sons&lt;/b&gt;" in message.html_body


def test_webui_commerce_asking_again_straight_away_does_not_send_it_again(
    page: Page, store_buyer_email: str, mailbox: Mailbox
) -> None:
    """The form answers as it always does, and a license just sent is not sent again.

    That is what keeps the page from being used to fill someone's inbox.
    """
    buy_a_license(page, store_buyer_email)
    expect_the_license_to_be_given(page)
    mailbox.wait_for(store_buyer_email)

    ask_for_the_license(page, store_buyer_email)

    expect(page.locator("#store-license-asked")).to_contain_text(
        "If that address has a license subscription"
    )
    assert len(mailbox.sent_to(store_buyer_email)) == 1


def test_webui_commerce_an_address_that_never_bought_gets_nothing_and_is_told_the_same(
    page: Page, store_buyer_email: str, mailbox: Mailbox
) -> None:
    """The answer can't be used to find out who has a license."""
    ask_for_the_license(page, store_buyer_email)

    asked = page.locator("#store-license-asked")
    expect(asked).to_contain_text(
        re.compile(r"If that address has a license subscription")
    )
    assert mailbox.sent_to(store_buyer_email) == []

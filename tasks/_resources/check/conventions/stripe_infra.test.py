"""The Stripe account, as Terraform sets it up, sells what the code says (ADR 0024)."""

import re
from pathlib import Path

import pytest
from jupiter.core.commerce.stripe_client import StripeClient
from jupiter.core.commerce.sub.stripe_event.stripe_event_type import StripeEventType
from jupiter.core.commerce.sub.subscription.billing_interval import BillingInterval
from jupiter.core.commerce.sub.subscription.price_lookup_key import PriceLookupKey

INFRA = Path(__file__).parents[4] / "infra"


def _stripe_module() -> str:
    """What Thrive sells in one Stripe account, which every account gets."""
    return (INFRA / "stripe" / "main.tf").read_text()


def _terraform_resources(kind: str) -> dict[str, str]:
    """The body of every resource of this kind in the Stripe module, by name."""
    terraform = _stripe_module()
    return {
        match.group(1): match.group(2)
        for match in re.finditer(
            rf'resource "{kind}" "(\w+)" \{{(.*?)\n\}}\n', terraform, re.DOTALL
        )
    }


def test_the_hosted_product_has_the_tax_code_of_personal_use_saas() -> None:
    """Managed Payments needs an eligible tax code on what it sells."""
    products = _terraform_resources("stripe_product")

    assert 'tax_code    = "txcd_10103000"' in products["thrive"]


def test_the_self_hosted_product_has_the_tax_code_of_personal_use_downloads() -> None:
    """Without one Managed Payments refuses to start a checkout for the license."""
    products = _terraform_resources("stripe_product")

    assert 'tax_code    = "txcd_10202000"' in products["thrive_self_hosted"]


def test_every_price_says_whether_tax_is_on_top_of_it() -> None:
    """Managed Payments adds tax by default: the price says so explicitly."""
    prices = _terraform_resources("stripe_price")

    assert len(prices) == len(PriceLookupKey)
    for name, body in prices.items():
        assert 'tax_behavior = "exclusive"' in body, name


def test_terraform_bills_each_price_as_often_as_the_code_says() -> None:
    terraform = _stripe_module()
    intervals = {BillingInterval.MONTHLY: "month", BillingInterval.YEARLY: "year"}

    for key in PriceLookupKey:
        found = re.search(
            rf'lookup_key\s*=\s*"{key.value}".*?recurring\s*\{{\s*interval\s*=\s*"(\w+)"',
            terraform,
            re.DOTALL,
        )

        assert found is not None, key
        assert found.group(1) == intervals[key.interval], key


def test_the_webhook_endpoint_asks_for_the_events_commerce_handles() -> None:
    terraform = _stripe_module()
    asked_for = {
        raw for raw in (str(t) for t in StripeEventType) if f'"{raw}"' in terraform
    }

    assert asked_for == {str(t) for t in StripeEventType}


def test_the_webhook_url_of_the_infra_config_ends_in_the_route() -> None:
    config = (Path(__file__).parents[4] / "infra" / "Config.infra").read_text()
    url = next(
        line.split("=", 1)[1]
        for line in config.splitlines()
        if line.startswith("STRIPE_PROD_WEBHOOK_URL=")
    )

    assert url.startswith("https://")
    assert url.endswith(StripeClient.WEBHOOK_ROUTE)


def test_stripe_listen_forwards_to_the_route() -> None:
    """What local instances forward to is the route the webhooks service serves."""
    template = (
        Path(__file__).parents[4] / "tasks" / "_resources" / "pm2.config.dev.js.hbs"
    ).read_text()

    assert (
        f'args: "listen --all-snapshot --forward-to {{{{webhooksServerUrl}}}}{StripeClient.WEBHOOK_ROUTE}"'
        in template
    )


def test_terraform_and_the_client_talk_the_same_api_version() -> None:
    assert f'stripe_api_version = "{StripeClient.API_VERSION}"' in _stripe_module()


@pytest.mark.parametrize("account", ["prod", "dev", "ci"])
def test_every_stripe_account_gets_what_thrive_sells(account: str) -> None:
    """One module, called for each Stripe account that is wired in."""
    terraform = (INFRA / "terraform.tf").read_text()

    assert f'module "stripe_{account}" {{\n  source = "./stripe"' in terraform


def test_the_picture_of_the_products_is_a_file_of_the_landing_page() -> None:
    """Stripe fetches it from the landing page's host, so the file has to be there."""
    terraform = (INFRA / "terraform.tf").read_text()
    found = re.search(
        r'stripe_product_images\s*=\s*\["\$\{var\.HOSTED_GLOBAL_LANDING_URL\}/([^"]+)"\]',
        terraform,
    )

    assert found is not None
    landing_public = Path(__file__).parents[4] / "src" / "landing" / "public"
    assert (landing_public / found.group(1)).is_file()


@pytest.mark.parametrize("task", ["plan", "apply", "import"])
def test_the_infra_tasks_hand_terraform_the_landing_url(task: str) -> None:
    root = Path(__file__).parents[4]
    config = (root / "src" / "Config.global").read_text()
    script = (root / "tasks" / "infra" / f"{task}.sh").read_text()

    assert re.search(
        r"^HOSTED_GLOBAL_LANDING_URL=https://\S+[^/]$", config, re.MULTILINE
    )
    assert (
        'export TF_VAR_HOSTED_GLOBAL_LANDING_URL="$HOSTED_GLOBAL_LANDING_URL"' in script
    )


def test_every_stripe_account_shows_the_picture_of_the_products() -> None:
    terraform = (INFRA / "terraform.tf").read_text()

    assert terraform.count("product_images = local.stripe_product_images") == 3


# The plans of the landing page, by the price Terraform sells each as.
_LANDING_PLAN_PRICES = {
    "cloud-monthly": "hosted_monthly",
    "cloud-yearly": "hosted_yearly",
    "self-hosted-yearly": "selfhosted_yearly",
}


def test_the_landing_page_asks_what_terraform_charges() -> None:
    """The page's prices are written by hand, so they are checked against Stripe's."""
    plans_ts = (
        Path(__file__).parents[4] / "src" / "landing" / "app" / "plans.ts"
    ).read_text()
    plans = {
        match.group(1): (int(match.group(2)), match.group(3))
        for match in re.finditer(
            r'id: "([\w-]+)",.*?price: (\d+),\s*per: "(\w+)"', plans_ts, re.DOTALL
        )
    }
    prices = _terraform_resources("stripe_price")

    assert set(plans) == set(_LANDING_PLAN_PRICES)
    for plan, price in _LANDING_PLAN_PRICES.items():
        amount, per = plans[plan]
        body = prices[price]
        assert f"unit_amount = {amount * 100}\n" in body, plan
        assert re.search(rf'interval = "{per}"', body), plan
        assert 'currency    = "usd"' in body, plan

"""The landing page and its terms say what the code does about paying (ADR 0024).

They are written by hand, so the trial, the grace and the prices they state are
checked against the code that grants them.
"""

import re
from pathlib import Path

from jupiter.core.commerce.sub.subscription.price_lookup_key import (
    HOSTED_GRACE_DAYS,
    SELFHOSTED_GRACE_DAYS,
)
from jupiter.core.licensing.license import INITIAL_LICENSE_DAYS

LANDING = Path(__file__).parents[4] / "src" / "landing" / "app"


def _plans_ts() -> str:
    return (LANDING / "plans.ts").read_text()


def _terms() -> str:
    return (LANDING / "routes" / "terms-conditions.tsx").read_text()


def _plan_price(plan: str) -> int:
    found = re.search(rf'id: "{plan}",.*?price: (\d+),', _plans_ts(), re.DOTALL)
    assert found is not None, plan
    return int(found.group(1))


def test_the_page_offers_the_trial_a_new_license_lasts() -> None:
    assert f"export const TRIAL_DAYS = {INITIAL_LICENSE_DAYS};" in _plans_ts()


def test_the_terms_give_the_trial_a_new_license_lasts() -> None:
    assert f"can be used free for {INITIAL_LICENSE_DAYS} days" in _terms()


def test_the_terms_give_the_grace_the_code_gives() -> None:
    assert (
        f"{HOSTED_GRACE_DAYS} days for the hosted plan and "
        f"{SELFHOSTED_GRACE_DAYS} days for a self-hosted license"
    ) in _terms()


def test_the_terms_ask_what_the_page_asks() -> None:
    terms = _terms()

    assert (
        f"at US${_plan_price('cloud-monthly')} per month or "
        f"US${_plan_price('cloud-yearly')} per year"
    ) in terms
    assert f"at US${_plan_price('self-hosted-yearly')} per year" in terms

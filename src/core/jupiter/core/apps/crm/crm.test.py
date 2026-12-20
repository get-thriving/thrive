"""Tests for what the CRM is told and answers."""

from jupiter.core.apps.crm.crm import (
    CrmDeploymentContext,
    CrmUpsertResult,
    CrmUserRejectedError,
)
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.testing.codecs import stored_and_read_back
from jupiter.core.universe import Universe


def test_the_deployment_is_told_as_plain_strings() -> None:
    """Which universe, environment and instance a user came from."""
    deployment = CrmDeploymentContext(
        universe=Universe("dev"), env=Env.LOCAL, instance=Instance("ci")
    )

    assert deployment.as_strings() == {
        "universe": "dev",
        "env": "local",
        "instance": "ci",
    }


def test_an_upsert_result_is_stored_and_read_back() -> None:
    """The CRM's id for the user and the revision there."""
    result = CrmUpsertResult(object_id="crm-1", revision=2)

    assert stored_and_read_back(result) == result


def test_a_rejected_user_is_an_error_of_its_own() -> None:
    """Which the sync tells apart from a failure."""
    assert issubclass(CrmUserRejectedError, Exception)

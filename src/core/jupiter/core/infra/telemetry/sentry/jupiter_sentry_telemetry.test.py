"""Tests for what Thrive fills in of the framework's Sentry telemetry (ADR 0026)."""

from types import SimpleNamespace
from typing import cast

from jupiter.core.config import JupiterGlobalProperties
from jupiter.core.infra.telemetry.sentry.jupiter_sentry_telemetry import (
    JupiterSentryTelemetry,
)


class _Inspectable(JupiterSentryTelemetry):
    """Says what it fills in, which the framework only reads in ``prepare``."""

    def release(self) -> str:
        return self._release()

    def environment(self) -> str:
        return self._environment()

    def tags(self) -> dict[str, str]:
        return dict(self._tags())

    def sensitive_headers(self) -> frozenset[str]:
        return self._sensitive_headers()

    def loggers_without_sentry_logs(self) -> tuple[str, ...]:
        return self._loggers_without_sentry_logs()


def _telemetry() -> _Inspectable:
    """The four properties the telemetry reads, as their values print."""
    global_properties = cast(
        JupiterGlobalProperties,
        SimpleNamespace(
            env="production", universe="thrive", instance="Main", version="1.2.3"
        ),
    )
    return _Inspectable(
        global_properties, "https://key@o0.ingest.sentry.io/0", service="webapi-srv"
    )


def test_events_say_which_release_and_environment_they_came_from() -> None:
    telemetry = _telemetry()

    assert telemetry.release() == "1.2.3"
    assert telemetry.environment() == "production"


def test_events_and_logs_say_which_universe_and_instance_they_came_from() -> None:
    """One query by universe or instance finds the issues and log lines of one deployment."""
    assert _telemetry().tags() == {"universe": "thrive", "instance": "Main"}


def test_stripes_signature_never_leaves_the_process() -> None:
    """The webhooks service gets it on every delivery, and it is a credential."""
    assert "stripe-signature" in _telemetry().sensitive_headers()


def test_the_loggers_that_print_what_partners_answered_stay_out_of_sentry_logs() -> (
    None
):
    """The email and CRM services repeat addresses in what they send back."""
    assert _telemetry().loggers_without_sentry_logs() == (
        "jupiter.core.apps.crm.impl",
        "jupiter.core.auth.sub.email_verification.impl",
    )

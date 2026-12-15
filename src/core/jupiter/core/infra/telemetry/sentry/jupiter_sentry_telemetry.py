"""Thrive's Sentry telemetry, on the framework's (ADR 0026)."""

from collections.abc import Mapping
from typing import Final

from jupiter.core.config import JupiterGlobalProperties
from jupiter.framework.telemetry.sentry.sentry import SentryTelemetry

# Stripe's signature of a delivery, which the webhooks service gets, and which is
# a credential like any other.
SENSITIVE_HEADERS: Final[frozenset[str]] = frozenset({"stripe-signature"})

# Of Thrive's own loggers, these print what a third party sent back, which Sentry
# Logs must not hold: the answers of the email and CRM services, which repeat
# addresses. What else gets logged is kept to ids and counts, and a test
# (`log_content.test.py`) holds the code to it.
LOGGERS_WITHOUT_SENTRY_LOGS: Final[tuple[str, ...]] = (
    "jupiter.core.apps.crm.impl",
    "jupiter.core.auth.sub.email_verification.impl",
)


class JupiterSentryTelemetry(SentryTelemetry[JupiterGlobalProperties]):
    """How one of Thrive's programs reports to Sentry.

    The framework reports errors, log lines, check-ins and traces the same way for
    any project. This says what is Thrive's: the release, environment, universe
    and instance from the global properties, Stripe's signature header and
    the loggers of Thrive's code that print content. Every entrypoint uses it, so
    none of them can leave one of these out.
    """

    def _release(self) -> str:
        return str(self._global_properties.version)

    def _environment(self) -> str:
        return str(self._global_properties.env)

    def _tags(self) -> Mapping[str, str]:
        return {
            "universe": str(self._global_properties.universe),
            "instance": str(self._global_properties.instance),
        }

    def _sensitive_headers(self) -> frozenset[str]:
        return SENSITIVE_HEADERS

    def _loggers_without_sentry_logs(self) -> tuple[str, ...]:
        return LOGGERS_WITHOUT_SENTRY_LOGS

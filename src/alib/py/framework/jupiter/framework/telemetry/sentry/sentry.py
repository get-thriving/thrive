"""Sentry telemetry provider (ADR 0025)."""

import signal
import threading
from types import FrameType
from typing import Final

import sentry_sdk
from jupiter.framework.telemetry.json_logging import prepare_json_logging
from jupiter.framework.telemetry.telemetry import Telemetry
from sentry_sdk.types import Event, Hint

_SENSITIVE_HEADERS: Final[frozenset[str]] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
    }
)

# Seconds the SDK waits to send what is queued when the process exits. The
# default, two, is short for a job that fails right before it stops.
_SHUTDOWN_TIMEOUT: Final[float] = 5.0


def scrub_event(event: Event, hint: Hint) -> Event | None:
    """Drop what could carry user content or credentials from an event.

    Thrive holds journals, plans and contacts, so nothing from a request's body,
    query string or cookies leaves the process, and neither do the headers that
    carry credentials.
    """
    _ = hint
    request = event.get("request")
    if request is not None:
        request.pop("data", None)
        request.pop("cookies", None)
        request.pop("query_string", None)
        headers = request.get("headers")
        if isinstance(headers, dict):
            request["headers"] = {
                name: value
                for name, value in headers.items()
                if name.lower() not in _SENSITIVE_HEADERS
            }
    return event


def _exit_normally_on_sigterm() -> None:
    """Turn SIGTERM into a normal exit, so the SDK gets to send what it queued.

    A process that SIGTERM kills runs no exit handlers, and a job that fails right
    before it is stopped loses its last events. Where something else, such as
    uvicorn, already owns SIGTERM, it is left alone: it shuts down cleanly.
    """
    if threading.current_thread() is not threading.main_thread():
        return
    if signal.getsignal(signal.SIGTERM) is not signal.SIG_DFL:
        return

    def exit_on_sigterm(signum: int, frame: FrameType | None) -> None:
        _ = frame
        raise SystemExit(128 + signum)

    signal.signal(signal.SIGTERM, exit_on_sigterm)


class SentryTelemetry(Telemetry):
    """Sentry telemetry provider."""

    _dsn: Final[str]
    _service: Final[str]
    _environment: Final[str]
    _release: Final[str]
    _instance: Final[str]

    def __init__(
        self,
        dsn: str | None,
        *,
        service: str,
        environment: str,
        release: str,
        instance: str,
    ) -> None:
        """Constructor."""
        self._dsn = (dsn or "").strip()
        self._service = service
        self._environment = environment
        self._release = release
        self._instance = instance

    def prepare(self) -> None:
        """Prepare the telemetry service."""
        if not self._dsn:
            # Left alone the SDK starts without a transport and sends nothing,
            # which is how errors went missing. Choosing Sentry and not saying
            # where it is is a mistake in the deployment, so stop here.
            raise ValueError(
                f"{self._service}: TELEMETRY=sentry needs a SENTRY_DSN; set one "
                "or use TELEMETRY=local"
            )

        # Sentry is reported to on top of the platform's log stream, never instead
        # of it. The stream stays the first place to look when something goes
        # wrong, and the only place logs go: Sentry gets issues, not the log
        # stream. It is JSON, so that a search can go by service, trace and
        # mutation, which an issue carries as tags.
        prepare_json_logging(
            service=self._service,
            environment=self._environment,
            instance=self._instance,
            version=self._release,
        )
        sentry_sdk.init(
            dsn=self._dsn,
            environment=self._environment,
            release=self._release,
            server_name=self._service,
            send_default_pii=False,
            max_request_body_size="never",
            enable_logs=False,
            before_send=scrub_event,
            shutdown_timeout=_SHUTDOWN_TIMEOUT,
        )
        sentry_sdk.set_tag("service", self._service)
        sentry_sdk.set_tag("instance", self._instance)
        _exit_normally_on_sigterm()

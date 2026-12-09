"""Sentry telemetry provider (ADR 0025)."""

import logging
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

# A service that keeps running checks in to its Sentry monitor on this interval,
# so one that is down, or cannot reach Sentry, is reported when its check-ins
# stop, whatever it logs (ADR 0025). Sentry decides it missed one after the
# margin, so a service is reported silent after about two intervals.
_HEARTBEAT_SECONDS: Final[float] = 300.0
_HEARTBEAT_MARGIN_MINUTES: Final[int] = 5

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


_LOGGER = logging.getLogger(__name__)


def heartbeat_monitor_slug(service: str) -> str:
    """The Sentry monitor a long-running service checks in to."""
    return f"heartbeat-{service}"


class SentryTelemetry(Telemetry):
    """Sentry telemetry provider."""

    _dsn: Final[str]
    _service: Final[str]
    _environment: Final[str]
    _release: Final[str]
    _instance: Final[str]
    _long_running: Final[bool]
    _stop_heartbeat: Final[threading.Event]

    def __init__(
        self,
        dsn: str | None,
        *,
        service: str,
        environment: str,
        release: str,
        instance: str,
        long_running: bool = False,
    ) -> None:
        """Constructor.

        A ``long_running`` service, one that serves until it is stopped, proves
        it is alive: it sends a canary event when it starts, so a deploy shows
        that its events reach its project, and it checks in to a monitor while
        it runs, so Sentry reports it when it goes silent. A job that runs and
        stops checks in for each run instead (see the cron app form).
        """
        self._dsn = (dsn or "").strip()
        self._service = service
        self._environment = environment
        self._release = release
        self._instance = instance
        self._long_running = long_running
        self._stop_heartbeat = threading.Event()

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
        if self._long_running:
            self._send_canary()
            self._start_heartbeat()

    def stop_heartbeat(self) -> None:
        """Stop checking in. For tests; a running service stops with its process."""
        self._stop_heartbeat.set()

    def _send_canary(self) -> None:
        """Send one deliberate event, which must show up in this service's project.

        It is one issue for the service however often it starts (the fingerprint
        is fixed), at info level so no alert rule treats it as a failure. The
        release is in its message, so a deploy is checked by finding one for the
        release that was deployed.
        """
        with sentry_sdk.new_scope() as scope:
            scope.set_tag("canary", "true")
            scope.fingerprint = ["canary", self._service]
            sentry_sdk.capture_message(
                f"canary: {self._service} {self._release} started", level="info"
            )

    def _check_in(self) -> None:
        sentry_sdk.crons.capture_checkin(
            monitor_slug=heartbeat_monitor_slug(self._service),
            status=sentry_sdk.crons.MonitorStatus.OK,
            monitor_config={
                "schedule": {
                    "type": "interval",
                    "value": int(_HEARTBEAT_SECONDS // 60),
                    "unit": "minute",
                },
                "checkin_margin": _HEARTBEAT_MARGIN_MINUTES,
                "max_runtime": 1,
                "timezone": "UTC",
            },
        )

    def _start_heartbeat(self) -> None:
        """Check in now, then every interval for as long as the process lives."""
        self._check_in()

        def beat() -> None:
            while not self._stop_heartbeat.wait(_HEARTBEAT_SECONDS):
                try:
                    self._check_in()
                except Exception:  # noqa: BLE001
                    # A failed check-in must not take the service down; if they
                    # stop, Sentry reports exactly that.
                    _LOGGER.warning("Could not check in to Sentry", exc_info=True)

        threading.Thread(target=beat, name="sentry-heartbeat", daemon=True).start()

"""Sentry telemetry provider (ADR 0026)."""

import logging
import os
import signal
import threading
from collections.abc import Callable, Mapping
from types import FrameType
from typing import Final

import sentry_sdk
from jupiter.framework.telemetry.json_logging import prepare_json_logging
from jupiter.framework.telemetry.log_context import current_log_context
from jupiter.framework.telemetry.telemetry import Telemetry
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.types import Event, Hint, Log, SamplingContext

_SENSITIVE_HEADERS: Final[frozenset[str]] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
        # Stripe's signature of a delivery, which the webhooks service gets.
        "stripe-signature",
    }
)

# The log lines Sentry Logs gets, which are those of Thrive's own code at this
# level and above. DEBUG stays on the platform's log stream: it is the most
# voluminous and the likeliest to hold something it should not.
_LOG_LEVEL: Final[int] = logging.INFO

# Only Thrive's loggers reach Sentry Logs. The libraries' do not: they print what
# Thrive does not control, such as the request lines of the web server, which
# carry the query string with an OAuth code in it, and the URLs of outgoing
# requests, which carry API keys.
_LOGGER_PREFIX: Final[str] = "jupiter."

# Of Thrive's own, these print what a person typed or what a third party sent
# back, which Sentry Logs must not hold: the titles of the entities a use case
# touched, and the answers of the email and CRM services, which repeat addresses.
# What else gets logged is kept to ids and counts, and a test holds the code to it.
LOGGERS_WITHOUT_SENTRY_LOGS: Final[tuple[str, ...]] = (
    "jupiter.framework.progress_reporter.reporters.logging",
    "jupiter.core.apps.crm.impl",
    "jupiter.core.auth.sub.email_verification.impl",
)

# A service that keeps running checks in to its Sentry monitor on this interval,
# so one that is down, or cannot reach Sentry, is reported when its check-ins
# stop, whatever it logs (ADR 0026). Sentry decides it missed one after the
# margin, so a service is reported silent after about two intervals.
_HEARTBEAT_SECONDS: Final[float] = 300.0
_HEARTBEAT_MARGIN_MINUTES: Final[int] = 5

# The share of requests that are traced unless the deployment says otherwise, and
# the variable it says it with. Tracing answers where the time of a slow request
# went, which errors cannot; it does not count anything, so a small share is
# enough, and the quota stays small (ADR 0026).
DEFAULT_TRACES_SAMPLE_RATE: Final[float] = 0.02
TRACES_SAMPLE_RATE_VARIABLE: Final[str] = "SENTRY_TRACES_SAMPLE_RATE"

# The paths the platform and the uptime monitors ask if a service is up on, all
# day, and which are not worth a trace.
_HEALTH_PATH_SUFFIX: Final[str] = "/healthz"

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
    # The user is the id and nothing else, however it got there (ADR 0026).
    if "user" in event:
        user = event["user"]
        user_id = user.get("id") if user is not None else None
        if user_id is None:
            del event["user"]
        else:
            event["user"] = {"id": str(user_id)}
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


def _strip_query(url: str) -> str:
    """A URL without its query string or fragment, which can carry tokens."""
    return url.split("?", 1)[0].split("#", 1)[0]


# What a span records about a URL, which can carry a token, an OAuth code or what
# someone searched for: the URL itself, and its query string on its own.
_SPAN_URL_KEYS: Final[tuple[str, ...]] = (
    "url",
    "url.full",
    "http.url",
    "http.target",
    "url.path",
)
_SPAN_QUERY_KEYS: Final[tuple[str, ...]] = (
    "http.query",
    "http.fragment",
    "url.query",
    "url.fragment",
)


def _scrub_span_data(data: object) -> None:
    if not isinstance(data, dict):
        return
    for key in _SPAN_QUERY_KEYS:
        data.pop(key, None)
    for key in _SPAN_URL_KEYS:
        value = data.get(key)
        if isinstance(value, str):
            data[key] = _strip_query(value)


def scrub_transaction(event: Event, hint: Hint) -> Event | None:
    """Scrub a trace as an error is: the request, the user and the URLs in spans.

    The description of an outgoing request span is its method and URL, which for
    the services Thrive calls out to carries keys and codes in the query string.
    The statements of the database spans keep their placeholders and no values.
    """
    scrubbed = scrub_event(event, hint)
    if scrubbed is None:
        return None
    request = scrubbed.get("request")
    if request is not None:
        url = request.get("url")
        if isinstance(url, str):
            request["url"] = _strip_query(url)
    trace = scrubbed.get("contexts", {}).get("trace")
    if trace is not None:
        _scrub_span_data(trace.get("data"))
    spans = scrubbed.get("spans")
    for span in spans if isinstance(spans, list) else []:
        description = span.get("description")
        op = span.get("op")
        if (
            isinstance(description, str)
            and isinstance(op, str)
            and op.startswith("http")
        ):
            # "GET https://host/path?query"
            span["description"] = " ".join(
                _strip_query(part) for part in description.split(" ")
            )
        _scrub_span_data(span.get("data"))
    return scrubbed


def parse_traces_sample_rate(raw: str | None) -> float:
    """The share of requests to trace: what the deployment says, or the default.

    Zero is a choice, and turns tracing off. What is not a number from 0 to 1 is
    a mistake in the deployment, which stops the start rather than send too much,
    or nothing, without anyone knowing.
    """
    text = (raw or "").strip()
    if text == "":
        return DEFAULT_TRACES_SAMPLE_RATE
    try:
        rate = float(text)
    except ValueError:
        rate = float("nan")
    if not 0.0 <= rate <= 1.0:
        raise ValueError(
            f"{TRACES_SAMPLE_RATE_VARIABLE} must be a number from 0 to 1, got {text!r}"
        )
    return rate


def trace_propagation_targets(env: Mapping[str, str]) -> list[str]:
    """Who is told the trace a request is in: the WebAPI, which the services call.

    Left alone the SDK sends its trace headers to every host an outgoing request
    goes to, which tells third parties our trace ids and the release.
    """
    targets = []
    for variable in ("WEBAPI_SERVER_HOST", "WEBAPI_URL"):
        value = env.get(variable, "").strip()
        if value != "":
            targets.append(value)
    return targets


def make_traces_sampler(rate: float) -> Callable[[SamplingContext], float]:
    """Decides which requests are traced: a share, never a health check.

    A trace that began in another service keeps the decision made there, so a
    request the WebUI traced is followed into the WebAPI whole.
    """

    def sample(context: SamplingContext) -> float:
        scope = context.get("asgi_scope")
        path = scope.get("path") if isinstance(scope, dict) else None
        if isinstance(path, str) and path.endswith(_HEALTH_PATH_SUFFIX):
            return 0.0
        parent_sampled = context.get("parent_sampled")
        if parent_sampled is not None:
            return 1.0 if parent_sampled else 0.0
        return rate

    return sample


def scrub_log(log: Log, hint: Hint) -> Log | None:
    """Keep out of Sentry Logs what is not Thrive's to say, and tag what is.

    A log line's message is free text, which no scrubber can clean, so what keeps
    it clean is where it comes from: only Thrive's own loggers send, and not those
    that print content (see the lists above). What is left is the arguments the
    message was built from, which are in the message already and are dropped, and
    what the line was written under: the trace, the mutation, the use case, and
    the user and workspace by their ids.
    """
    _ = hint
    attributes = log["attributes"]
    logger_name = attributes.get("logger.name")
    if not isinstance(logger_name, str) or not logger_name.startswith(_LOGGER_PREFIX):
        return None
    if logger_name.startswith(LOGGERS_WITHOUT_SENTRY_LOGS):
        return None
    for name in [n for n in attributes if n.startswith("sentry.message.parameter")]:
        del attributes[name]
    for name, value in current_log_context().items():
        # Sentry's own name for who it was is the one it groups users by.
        attributes["user.id" if name == "user_id" else name] = value
    return log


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
    _universe: Final[str]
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
        universe: str,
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
        self._universe = universe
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
        # of it. The stream stays whole, and the first place to look when Sentry
        # itself is what has gone wrong; Sentry gets issues, and the log lines of
        # Thrive's own code, scrubbed (see ``scrub_log``). The stream is JSON, so
        # that a search can go by service, trace, mutation, user and workspace,
        # which an issue carries as tags and a log line as attributes.
        prepare_json_logging(
            service=self._service,
            environment=self._environment,
            universe=self._universe,
            instance=self._instance,
            version=self._release,
        )
        trace_rate = parse_traces_sample_rate(
            os.environ.get(TRACES_SAMPLE_RATE_VARIABLE)
        )
        sentry_sdk.init(
            dsn=self._dsn,
            environment=self._environment,
            release=self._release,
            server_name=self._service,
            send_default_pii=False,
            max_request_body_size="never",
            enable_logs=True,
            integrations=[LoggingIntegration(sentry_logs_level=_LOG_LEVEL)],
            before_send=scrub_event,
            before_send_log=scrub_log,
            before_send_transaction=scrub_transaction,
            shutdown_timeout=_SHUTDOWN_TIMEOUT,
            # A job has its check-ins, which say how long a run took, and little to
            # trace; a service that keeps running is what a slow request is traced
            # in. The rate is read either way, so a bad one is found at the start.
            traces_sampler=(
                make_traces_sampler(trace_rate) if self._long_running else None
            ),
            trace_propagation_targets=trace_propagation_targets(os.environ),
        )
        sentry_sdk.set_tag("service", self._service)
        sentry_sdk.set_tag("universe", self._universe)
        sentry_sdk.set_tag("instance", self._instance)
        # The same two, on log lines, which carry attributes and not tags.
        sentry_sdk.get_global_scope().set_attributes(
            {
                "service": self._service,
                "universe": self._universe,
                "instance": self._instance,
            }
        )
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

"""Sentry telemetry provider (ADR 0026)."""

import abc
import logging
import signal
import threading
from collections.abc import Mapping
from types import FrameType
from typing import Final, Generic, TypeVar
from urllib.parse import urlsplit

import sentry_sdk
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.telemetry.json_logging import prepare_json_logging
from jupiter.framework.telemetry.log_context import current_log_context
from jupiter.framework.telemetry.telemetry import Telemetry
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.types import (
    Breadcrumb,
    BreadcrumbHint,
    Event,
    Hint,
    Log,
    SamplingContext,
)

_LOGGER = logging.getLogger(__name__)

# The headers that carry credentials, which never leave the process. A project
# adds its partners' (see ``SentryTelemetry._sensitive_headers``).
_SENSITIVE_HEADERS: Final[frozenset[str]] = frozenset(
    {
        "authorization",
        "proxy-authorization",
        "cookie",
        "set-cookie",
        "x-api-key",
    }
)

# The log lines Sentry Logs gets, which are those of the program's own code at
# this level and above. DEBUG stays on the platform's log stream: it is the most
# voluminous and the likeliest to hold something it should not.
_LOG_LEVEL: Final[int] = logging.INFO

# Only the loggers of the code in the `jupiter` namespace, the framework's and
# what is built on it, reach Sentry Logs. The libraries' do not: they print what
# the program does not control, such as the request lines of the web server,
# which carry the query string with an OAuth code in it, and the URLs of outgoing
# requests, which carry API keys.
_LOGGER_PREFIX: Final[str] = "jupiter."

# Of the framework's own loggers, these print what a person typed, which Sentry
# Logs must not hold: the titles of the entities a use case touched. A project
# adds its own (see ``SentryTelemetry._loggers_without_sentry_logs``). What else
# gets logged is kept to ids and counts.
FRAMEWORK_LOGGERS_WITHOUT_SENTRY_LOGS: Final[tuple[str, ...]] = (
    "jupiter.framework.progress_reporter.reporters.logging",
)

# A service that keeps running checks in to its Sentry monitor on this interval,
# so one that is down, or cannot reach Sentry, is reported when its check-ins
# stop, whatever it logs (ADR 0026). Sentry decides it missed one after the
# margin, so a service is reported silent after about two intervals.
_HEARTBEAT_SECONDS: Final[float] = 300.0
_HEARTBEAT_MARGIN_MINUTES: Final[int] = 5

# The paths the platform and the uptime monitors ask if a service is up on, all
# day, and which are not worth a trace.
_HEALTH_PATH_SUFFIX: Final[str] = "/healthz"

# Seconds the SDK waits to send what is queued when the process exits. The
# default, two, is short for a job that fails right before it stops.
_SHUTDOWN_TIMEOUT: Final[float] = 5.0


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


_GlobalPropertiesT = TypeVar("_GlobalPropertiesT", bound=GlobalProperties)


class SentryTelemetry(Telemetry, abc.ABC, Generic[_GlobalPropertiesT]):
    """Sentry telemetry provider.

    It reports errors, log lines, check-ins and traces the same way for any
    project. What only the project knows (its release, its environment, the tags
    that say where a program runs, its partners' headers and its own loggers that
    print content) a project says by subclassing it, as it does use cases, and
    reading it from its global properties.
    """

    _global_properties: _GlobalPropertiesT
    _dsn: Final[str]
    _service: Final[str]
    _long_running: Final[bool]
    _traces_sample_rate: Final[float]
    _trace_propagation_targets: Final[tuple[str, ...]]
    _stop_heartbeat: Final[threading.Event]

    def __init__(
        self,
        global_properties: _GlobalPropertiesT,
        dsn: str | None,
        *,
        service: str,
        long_running: bool = False,
        traces_sample_rate: float = 0.0,
        trace_propagation_targets: tuple[str, ...] = (),
    ) -> None:
        """Constructor.

        The ``service`` is the program, as its tag names it and as its monitor is
        named.

        A ``long_running`` service, one that serves until it is stopped, proves
        it is alive: it sends a canary event when it starts, so a deploy shows
        that its events reach its project, and it checks in to a monitor while
        it runs, so Sentry reports it when it goes silent. A job that runs and
        stops checks in for each run instead (see the cron app form).

        The ``traces_sample_rate`` is the share of requests such a service traces,
        from 0 to 1. Tracing answers where the time of a slow request went, which
        errors cannot; it does not count anything, so a small share is enough
        (ADR 0026). What is not a share is a mistake in the deployment, which
        stops the start rather than send too much, or nothing, without anyone
        knowing. A job does not trace: its check-ins say how long a run took.

        The ``trace_propagation_targets`` are the hosts, or the start of the URLs,
        that are told the trace a request is in. None other is.
        """
        if not 0.0 <= traces_sample_rate <= 1.0:
            raise ValueError(
                f"{service}: the share of requests to trace must be a number from "
                f"0 to 1, got {traces_sample_rate}"
            )
        self._global_properties = global_properties
        self._dsn = (dsn or "").strip()
        self._service = service
        self._long_running = long_running
        self._traces_sample_rate = traces_sample_rate
        self._trace_propagation_targets = trace_propagation_targets
        self._stop_heartbeat = threading.Event()

    @abc.abstractmethod
    def _release(self) -> str:
        """The version of the program, which every event names."""

    @abc.abstractmethod
    def _environment(self) -> str:
        """Sentry's environment for everything the program sends, such as ``production``."""

    @abc.abstractmethod
    def _tags(self) -> Mapping[str, str]:
        """The project's tags, on every event and log line and in every JSON log line.

        They go next to the ``service`` tag, which the framework sets.
        """

    def _sensitive_headers(self) -> frozenset[str]:
        """Request headers that never leave the process, on top of the framework's.

        Compared without regard to case. None, unless the project has some.
        """
        return frozenset()

    def _loggers_without_sentry_logs(self) -> tuple[str, ...]:
        """Loggers, by name prefix, that print content, on top of the framework's.

        Their lines stay out of Sentry Logs. None, unless the project has some.
        """
        return ()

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

        release = self._release()
        environment = self._environment()
        project_tags = dict(self._tags())
        # The program's own tag, which the project's go next to.
        tags = {"service": self._service, **project_tags}

        # Sentry is reported to on top of the platform's log stream, never instead
        # of it. The stream stays whole, and the first place to look when Sentry
        # itself is what has gone wrong; Sentry gets issues, and the log lines of
        # the program's own code, scrubbed (see ``_scrub_log``). The stream is
        # JSON, so that a search can go by service, trace, mutation, user and the
        # project's tags, which an issue carries as tags and a log line as
        # attributes.
        prepare_json_logging(
            fields={
                "service": self._service,
                "environment": environment,
                **project_tags,
                "version": release,
            }
        )
        sentry_sdk.init(
            dsn=self._dsn,
            environment=environment,
            release=release,
            server_name=self._service,
            send_default_pii=False,
            max_request_body_size="never",
            # They hold whatever the code was working on: entities, users and the
            # arguments of mutations.
            include_local_variables=False,
            enable_logs=True,
            integrations=[LoggingIntegration(sentry_logs_level=_LOG_LEVEL)],
            before_send=self._scrub_event,
            before_breadcrumb=self._scrub_breadcrumb,
            before_send_log=self._scrub_log,
            before_send_transaction=self._scrub_transaction,
            shutdown_timeout=_SHUTDOWN_TIMEOUT,
            traces_sampler=self._sample_trace if self._long_running else None,
            # Left alone the SDK sends its trace headers to every host an outgoing
            # request goes to, which tells third parties our trace ids and the
            # release.
            trace_propagation_targets=list(self._trace_propagation_targets),
        )
        for name, value in tags.items():
            sentry_sdk.set_tag(name, value)
        # The same, on log lines, which carry attributes and not tags.
        sentry_sdk.get_global_scope().set_attributes(dict(tags))
        self._exit_normally_on_sigterm()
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
                f"canary: {self._service} {self._release()} started", level="info"
            )

    def _check_in(self) -> None:
        sentry_sdk.crons.capture_checkin(
            monitor_slug=f"heartbeat-{self._service}",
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

    def _scrub_event(self, event: Event, hint: Hint) -> Event | None:
        """Drop what could carry user content or credentials from an event.

        What people keep in the program is theirs, so nothing from a request's
        body, query string or cookies leaves the process, and neither do the
        headers that carry credentials.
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
                sensitive_headers = _SENSITIVE_HEADERS | {
                    header.lower() for header in self._sensitive_headers()
                }
                request["headers"] = {
                    name: value
                    for name, value in headers.items()
                    if name.lower() not in sensitive_headers
                }
        return event

    def _scrub_transaction(self, event: Event, hint: Hint) -> Event | None:
        """Scrub a trace as an error is: the request, the user and the URLs in spans.

        The description of an outgoing request span is its method and URL, which
        for the services the program calls out to carries keys and codes in the
        query string.
        The statements of the database spans keep their placeholders and no values.
        """
        scrubbed = self._scrub_event(event, hint)
        if scrubbed is None:
            return None
        request = scrubbed.get("request")
        if request is not None:
            url = request.get("url")
            if isinstance(url, str):
                request["url"] = self._strip_query(url)
        trace = scrubbed.get("contexts", {}).get("trace")
        if trace is not None:
            self._scrub_span_data(trace.get("data"))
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
                    self._strip_query(part) for part in description.split(" ")
                )
            self._scrub_span_data(span.get("data"))
        return scrubbed

    def _scrub_span_data(self, data: object) -> None:
        """Take the query strings out of what a span records about a URL."""
        if not isinstance(data, dict):
            return
        for key in _SPAN_QUERY_KEYS:
            data.pop(key, None)
        for key in _SPAN_URL_KEYS:
            value = data.get(key)
            if isinstance(value, str):
                data[key] = self._strip_query(value)

    @staticmethod
    def _strip_query(url: str) -> str:
        """A URL without its query string or fragment, which can carry tokens."""
        return url.split("?", 1)[0].split("#", 1)[0]

    def _scrub_log(self, log: Log, hint: Hint) -> Log | None:
        """Keep out of Sentry Logs what is not the program's to say, and tag what is.

        A log line's message is free text, which no scrubber can clean, so what
        keeps it clean is where it comes from: only the program's own loggers
        send, and not those that print content. What is left is the arguments the
        message was built from, which are in the message already and are dropped,
        and what the line was written under: the trace, the mutation, the use
        case, and the user by id with the tags of who it is.
        """
        _ = hint
        attributes = log["attributes"]
        if not self._is_logger_for_sentry(attributes.get("logger.name")):
            return None
        for name in [n for n in attributes if n.startswith("sentry.message.parameter")]:
            del attributes[name]
        for name, value in current_log_context().items():
            # Sentry's own name for who it was is the one it groups users by.
            attributes["user.id" if name == "user_id" else name] = value
        return log

    def _scrub_breadcrumb(
        self, crumb: Breadcrumb, hint: BreadcrumbHint
    ) -> Breadcrumb | None:
        """Hold the trail that led to an error to the rules of what else is sent.

        A log line in it is one that Sentry Logs would get too. An outgoing
        request keeps its method, its host and how it was answered: its path can
        name who it was about (a contact by their email address), and its query
        string can carry a key.
        """
        _ = hint
        if crumb.get("type") == "log":
            return crumb if self._is_logger_for_sentry(crumb.get("category")) else None
        data = crumb.get("data")
        if crumb.get("type") == "http" and isinstance(data, dict):
            for key in _SPAN_QUERY_KEYS:
                data.pop(key, None)
            for key in _SPAN_URL_KEYS:
                value = data.get(key)
                if isinstance(value, str):
                    data[key] = self._origin(value)
        return crumb

    def _is_logger_for_sentry(self, logger_name: object) -> bool:
        """Whether a logger is the program's own and not one that prints content."""
        return (
            isinstance(logger_name, str)
            and logger_name.startswith(_LOGGER_PREFIX)
            and not logger_name.startswith(
                (
                    *FRAMEWORK_LOGGERS_WITHOUT_SENTRY_LOGS,
                    *self._loggers_without_sentry_logs(),
                )
            )
        )

    @staticmethod
    def _origin(url: str) -> str:
        """The scheme and host of a URL, without what it may say about someone."""
        try:
            parts = urlsplit(url)
            return f"{parts.scheme}://{parts.hostname}" if parts.hostname else ""
        except ValueError:
            return ""

    def _sample_trace(self, context: SamplingContext) -> float:
        """Decide whether a request is traced: a share are, and never a health check.

        A trace that began in another service keeps the decision made there, so a
        request that is traced when it comes in is followed whole.
        """
        scope = context.get("asgi_scope")
        path = scope.get("path") if isinstance(scope, dict) else None
        if isinstance(path, str) and path.endswith(_HEALTH_PATH_SUFFIX):
            return 0.0
        parent_sampled = context.get("parent_sampled")
        if parent_sampled is not None:
            return 1.0 if parent_sampled else 0.0
        return self._traces_sample_rate

    @staticmethod
    def _exit_normally_on_sigterm() -> None:
        """Turn SIGTERM into a normal exit, so the SDK gets to send what it queued.

        A process that SIGTERM kills runs no exit handlers, and a job that fails
        right before it is stopped loses its last events. Where something else,
        such as uvicorn, already owns SIGTERM, it is left alone: it shuts down
        cleanly.
        """
        if threading.current_thread() is not threading.main_thread():
            return
        if signal.getsignal(signal.SIGTERM) is not signal.SIG_DFL:
            return

        def exit_on_sigterm(signum: int, frame: FrameType | None) -> None:
            _ = frame
            raise SystemExit(128 + signum)

        signal.signal(signal.SIGTERM, exit_on_sigterm)

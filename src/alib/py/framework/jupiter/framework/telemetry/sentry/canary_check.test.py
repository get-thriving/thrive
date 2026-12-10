"""Tests for the canary check, against a fake Sentry."""

import json
import threading
from collections.abc import Iterator
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Any, ClassVar
from urllib.parse import parse_qs, urlparse

import pytest
from jupiter.framework.telemetry.sentry.canary_check import (
    CanaryResult,
    SentryApi,
    SentryApiError,
    check_canaries,
    main,
)

_TOKEN = "sntrys_test"


class _FakeSentry(BaseHTTPRequestHandler):
    """Knows two projects; ``canaries`` says which have a canary for which release."""

    canaries: ClassVar[dict[str, set[str]]] = {}
    seen_auth: ClassVar[list[str | None]] = []
    requests: ClassVar[list[str]] = []

    def do_GET(self) -> None:  # noqa: N802
        url = urlparse(self.path)
        query = parse_qs(url.query)
        type(self).seen_auth.append(self.headers.get("Authorization"))
        type(self).requests.append(self.path)
        projects = {"api": "11", "webui": "22"}
        status, body = 200, None  # type: ignore[var-annotated]
        parts = url.path.strip("/").split("/")
        if parts[:3] == ["api", "0", "projects"]:
            slug = parts[4]
            if slug in projects:
                body = {"id": projects[slug], "slug": slug}
            else:
                status, body = 404, {"detail": "not found"}
        elif parts[:3] == ["api", "0", "organizations"] and parts[4] == "issues":
            project = next(k for k, v in projects.items() if v == query["project"][0])
            releases = type(self).canaries.get(project, set())
            wanted = query["query"][0].split("release:")[1]
            body = [{"title": "canary"}] if wanted in releases else []
        self.send_response(status)
        self.end_headers()
        self.wfile.write(json.dumps(body).encode())

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        """Quiet."""


@pytest.fixture()
def sentry_url() -> Iterator[str]:
    _FakeSentry.canaries = {}
    _FakeSentry.seen_auth = []
    _FakeSentry.requests = []
    server = HTTPServer(("127.0.0.1", 0), _FakeSentry)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


def test_a_project_with_the_canary_of_the_release_is_found(sentry_url: str) -> None:
    _FakeSentry.canaries = {"api": {"1.3.3"}, "webui": {"1.3.3"}}

    results = check_canaries(
        SentryApi(sentry_url, _TOKEN), "org", "1.3.3", ["api", "webui"]
    )

    assert results == [CanaryResult("api", True), CanaryResult("webui", True)]
    assert set(_FakeSentry.seen_auth) == {f"Bearer {_TOKEN}"}


def test_a_project_with_only_an_older_releases_canary_is_missing(
    sentry_url: str,
) -> None:
    _FakeSentry.canaries = {"api": {"1.3.2"}, "webui": {"1.3.3"}}

    results = check_canaries(
        SentryApi(sentry_url, _TOKEN), "org", "1.3.3", ["api", "webui"]
    )

    assert results == [CanaryResult("api", False), CanaryResult("webui", True)]


def test_a_late_canary_is_waited_for(sentry_url: str) -> None:
    _FakeSentry.canaries = {"api": set(), "webui": {"1.3.3"}}
    clock = [0.0]

    def sleep(seconds: float) -> None:
        clock[0] += seconds
        if clock[0] >= 30:  # The deploy finishes rolling out.
            _FakeSentry.canaries["api"] = {"1.3.3"}

    results = check_canaries(
        SentryApi(sentry_url, _TOKEN),
        "org",
        "1.3.3",
        ["api", "webui"],
        wait_seconds=120,
        poll_seconds=15,
        sleep=sleep,
        monotonic=lambda: clock[0],
    )

    assert all(result.found for result in results)
    assert clock[0] == 30  # It stopped waiting as soon as it had everything.


def test_it_gives_up_when_the_wait_is_over(sentry_url: str) -> None:
    clock = [0.0]

    def sleep(seconds: float) -> None:
        clock[0] += seconds

    results = check_canaries(
        SentryApi(sentry_url, _TOKEN),
        "org",
        "1.3.3",
        ["api"],
        wait_seconds=60,
        poll_seconds=15,
        sleep=sleep,
        monotonic=lambda: clock[0],
    )

    assert results == [CanaryResult("api", False)]
    assert clock[0] == 60


def test_an_unknown_project_is_an_error_not_a_missing_canary(
    sentry_url: str,
) -> None:
    with pytest.raises(SentryApiError, match="404"):
        check_canaries(SentryApi(sentry_url, _TOKEN), "org", "1.3.3", ["nope"])


def test_the_exit_code_says_whether_every_canary_arrived(
    sentry_url: str, capsys: pytest.CaptureFixture[str]
) -> None:
    base = ["--token", _TOKEN, "--organization", "org", "--url", sentry_url]
    base += ["--wait", "0", "--project", "api", "--project", "webui"]

    _FakeSentry.canaries = {"api": {"1.3.3"}, "webui": {"1.3.3"}}
    assert main([*base, "--release", "1.3.3"]) == 0

    _FakeSentry.canaries = {"api": {"1.3.3"}}
    assert main([*base, "--release", "1.3.3"]) == 1
    out = capsys.readouterr().out
    assert "MISSING webui 1.3.3" in out
    assert "ok      api 1.3.3" in out


def test_an_api_that_cannot_be_asked_exits_with_its_own_code(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code = main(
        [
            "--token",
            "t",
            "--organization",
            "o",
            "--release",
            "1",
            "--wait",
            "0",
            "--url",
            "http://127.0.0.1:9",
            "--project",
            "api",
        ]
    )

    assert code == 2
    assert "Could not check" in capsys.readouterr().err

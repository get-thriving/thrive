"""Checks that each service's deploy sent its canary to its own project (ADR 0026).

A long-running service sends one canary event when it starts, with its release in
the message. After a deploy this asks Sentry whether each project has one for the
release that was deployed: a service whose events do not arrive, because its DSN
is wrong, missing or the wrong project's, shows up here, when a deploy can still
be rolled back, and not weeks later as an error that was never reported.

Run it through ``mise run infra:check-sentry``.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Final

# The projects of the services that send a canary: the ones that keep running.
CANARY_PROJECTS: Final[tuple[str, ...]] = (
    "webapi-srv",
    "api",
    "mcp",
    "webhooks",
    "webui",
    "published",
)

_REQUEST_TIMEOUT_SECONDS: Final[float] = 30.0


class SentryApiError(Exception):
    """Sentry's API refused a request, or could not be reached."""


@dataclass(frozen=True)
class CanaryResult:
    """Whether a project has the canary of a release."""

    project: str
    found: bool


class SentryApi:
    """The bit of Sentry's API this needs, with a token that can read projects and issues."""

    def __init__(self, base_url: str, token: str) -> None:
        """Constructor."""
        self._base_url = base_url.rstrip("/")
        self._token = token

    def _get(self, path: str, query: dict[str, str] | None = None) -> object:
        url = f"{self._base_url}{path}"
        if query:
            url += "?" + urllib.parse.urlencode(query)
        request = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {self._token}"}
        )
        try:
            with urllib.request.urlopen(  # nosec B310
                request, timeout=_REQUEST_TIMEOUT_SECONDS
            ) as response:
                return json.load(response)
        except urllib.error.HTTPError as err:
            raise SentryApiError(f"{path}: Sentry answered {err.code}") from err
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as err:
            raise SentryApiError(f"{path}: {err}") from err

    def project_id(self, organization: str, project: str) -> str:
        """The id of a project, which the issue search is by."""
        body = self._get(f"/api/0/projects/{organization}/{project}/")
        if not isinstance(body, dict) or "id" not in body:
            raise SentryApiError(f"{project}: no such project in {organization}")
        return str(body["id"])

    def has_canary(self, organization: str, project_id: str, release: str) -> bool:
        """Whether the project has had a canary event for a release in the last day."""
        body = self._get(
            f"/api/0/organizations/{organization}/issues/",
            {
                "project": project_id,
                "query": f"canary:true release:{release}",
                "statsPeriod": "1d",
            },
        )
        return isinstance(body, list) and len(body) > 0


def check_canaries(
    api: SentryApi,
    organization: str,
    release: str,
    projects: Sequence[str],
    *,
    wait_seconds: float = 0.0,
    poll_seconds: float = 15.0,
    sleep: Callable[[float], None] = time.sleep,
    monotonic: Callable[[], float] = time.monotonic,
) -> list[CanaryResult]:
    """Look for each project's canary, waiting up to ``wait_seconds`` for late ones.

    A deploy takes minutes to roll out, so the first look can find nothing.
    """
    ids = {project: api.project_id(organization, project) for project in projects}
    deadline = monotonic() + wait_seconds
    missing = list(projects)
    found: set[str] = set()
    while True:
        for project in list(missing):
            if api.has_canary(organization, ids[project], release):
                found.add(project)
                missing.remove(project)
        if not missing or monotonic() >= deadline:
            break
        sleep(poll_seconds)
    return [CanaryResult(project, project in found) for project in projects]


def main(argv: Sequence[str] | None = None) -> int:
    """Run the check; the exit code is 0 if every project had its canary."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token", required=True, help="A Sentry auth token")
    parser.add_argument("--organization", required=True)
    parser.add_argument("--release", required=True, help="The version deployed")
    parser.add_argument("--url", default="https://sentry.io")
    parser.add_argument(
        "--wait",
        type=float,
        default=600.0,
        help="Seconds to wait for a deploy still rolling out",
    )
    parser.add_argument("--project", action="append", dest="projects")
    args = parser.parse_args(argv)

    try:
        results = check_canaries(
            SentryApi(args.url, args.token),
            args.organization,
            args.release,
            args.projects or list(CANARY_PROJECTS),
            wait_seconds=args.wait,
        )
    except SentryApiError as err:
        print(f"Could not check: {err}", file=sys.stderr)
        return 2

    for result in results:
        mark = "ok     " if result.found else "MISSING"
        print(f"{mark} {result.project} {args.release}")
    return 0 if all(result.found for result in results) else 1


if __name__ == "__main__":
    sys.exit(main())

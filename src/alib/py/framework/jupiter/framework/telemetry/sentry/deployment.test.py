"""Tests that every deployed service can report to its own Sentry project.

Services went missing from Sentry for two reasons that no code test can see: a
service on Render that never set ``TELEMETRY`` and so ran on ``local``, and one
``SENTRY_DSN`` shared by all of them. These read ``render.yaml``, the Terraform,
the Dockerfiles and the entrypoints and check that they agree (ADR 0026).
"""

import re
from pathlib import Path
from typing import Any, Final

import yaml
from jupiter.framework.telemetry.sentry.canary_check import CANARY_PROJECTS

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_PYTHON_DOCKERFILE: Final[re.Pattern[str]] = re.compile(
    r"^\./src/(webapi|api|mcp|webhooks)/"
)
_NODE_DOCKERFILE: Final[re.Pattern[str]] = re.compile(r"^\./src/(webui|published)/")


def _render() -> dict[str, Any]:  # type: ignore[explicit-any]
    """The blueprint."""
    return yaml.safe_load((_ROOT / "render.yaml").read_text())  # type: ignore[no-any-return]


def _services(pattern: re.Pattern[str]) -> dict[str, list[dict[str, Any]]]:  # type: ignore[explicit-any]
    """The env vars of each service on Render whose Dockerfile matches, by service name."""
    return {
        service["name"]: service.get("envVars", [])
        for service in _render()["services"]
        if pattern.match(service.get("dockerfilePath", ""))
    }


def _python_services() -> dict[str, list[dict[str, Any]]]:  # type: ignore[explicit-any]
    """The env vars of each Python service on Render, by service name."""
    return _services(_PYTHON_DOCKERFILE)


def _node_services() -> dict[str, list[dict[str, Any]]]:  # type: ignore[explicit-any]
    """The env vars of each Node service on Render (webui, published), by service name."""
    return _services(_NODE_DOCKERFILE)


def _reporting_services() -> dict[str, list[dict[str, Any]]]:  # type: ignore[explicit-any]
    """Every service that reports to Sentry."""
    return {**_python_services(), **_node_services()}


def _group(name: str) -> list[dict[str, Any]]:  # type: ignore[explicit-any]
    """The env vars of an env var group."""
    (group,) = [g for g in _render()["envVarGroups"] if g["name"] == name]
    return group["envVars"]  # type: ignore[no-any-return]


def _terraform() -> str:
    """The Terraform of the infrastructure."""
    return (_ROOT / "infra" / "terraform.tf").read_text()


def _sentry_projects_by_service() -> dict[str, str]:
    """The Terraform Sentry project resource of each key of ``local.sentry_projects``."""
    block = re.search(r"sentry_projects = \{(.*?)\n  \}", _terraform(), re.S)
    assert block is not None
    return dict(re.findall(r'"([\w-]+)"\s*= sentry_project\.(\w+)', block.group(1)))


def test_there_are_python_services_to_check() -> None:
    """A guard against the tests below passing for want of anything to look at."""
    services = _python_services()

    assert "jupiter-webapi-srv" in services
    assert "jupiter-api" in services
    assert "jupiter-mcp" in services
    assert len(services) >= 15


def test_the_node_services_are_found() -> None:
    """A guard, as for the Python services."""
    assert set(_node_services()) == {"jupiter-webui", "jupiter-published"}


def test_every_service_reports_to_sentry_in_production() -> None:
    """Either through the shared config group or on its own, never by default."""
    config_group = {e["key"]: e for e in _group("jupiter-webapi-config")}
    for name, env_vars in _reporting_services().items():
        own = {e["key"]: e for e in env_vars if "key" in e}
        uses_config_group = any(
            e.get("fromGroup") == "jupiter-webapi-config" for e in env_vars
        )
        telemetry = own.get("TELEMETRY") or (
            config_group.get("TELEMETRY") if uses_config_group else None
        )
        assert telemetry is not None, f"{name} sets no TELEMETRY, so it runs on local"
        assert telemetry["value"] == "sentry", name
        assert telemetry.get("previewValue") == "local", name


def test_every_service_has_a_dsn_of_its_own() -> None:
    """One DSN per service, set on the service, and none shared through a group."""
    for name, env_vars in _reporting_services().items():
        dsns = [e for e in env_vars if e.get("key") == "SENTRY_DSN"]
        assert len(dsns) == 1, f"{name} needs exactly one SENTRY_DSN of its own"
        assert dsns[0].get("sync") is False, name

    for group in _render()["envVarGroups"]:
        assert "SENTRY_DSN" not in {e["key"] for e in group["envVars"]}, group["name"]


def test_every_service_has_a_sentry_project_and_dsn_in_terraform() -> None:
    """The DSN a service is told to use exists, in a project declared for it."""
    projects = _sentry_projects_by_service()
    declared = set(re.findall(r'resource "sentry_project" "(\w+)"', _terraform()))

    for name in _reporting_services():
        assert name in projects, f"terraform has no Sentry project for {name}"
    assert set(projects.values()) <= declared
    assert 'output "sentry_dsns"' in _terraform()


def test_entrypoints_name_the_service_that_runs_them() -> None:
    """The ``service`` tag on every event is the Render service name, minus ``jupiter-``."""
    services = {name.removeprefix("jupiter-") for name in _python_services()}
    entrypoints = list((_ROOT / "src").glob("**/jupiter.py"))
    named: set[str] = set()
    for entrypoint in entrypoints:
        for service in re.findall(r'service="([\w-]+)"', entrypoint.read_text()):
            named.add(service)

    assert named == services


def test_node_images_name_the_service_that_runs_them() -> None:
    """``SENTRY_SERVICE`` in each Node image is the Render service name, minus ``jupiter-``."""
    for name in _node_services():
        short = name.removeprefix("jupiter-")
        dockerfile = (_ROOT / "src" / short / "Dockerfile").read_text()

        assert f"ENV SENTRY_SERVICE={short}\n" in dockerfile, name


def _web_services() -> set[str]:
    """The services on Render that keep running, minus the ``jupiter-`` prefix."""
    return {
        service["name"].removeprefix("jupiter-")
        for service in _render()["services"]
        if service["type"] == "web" and service["name"] in _reporting_services()
    }


def test_the_canary_check_covers_exactly_the_services_that_keep_running() -> None:
    """A cron job proves itself with check-ins; a server needs a canary to be checked."""
    assert set(CANARY_PROJECTS) == _web_services()


def test_every_canary_project_exists_in_terraform_with_its_slug() -> None:
    """The check looks a project up by slug, so a renamed one would make it fail."""
    slugs = set(
        re.findall(
            r'resource "sentry_project" "\w+" \{.*?slug\s*= "([\w-]+)"',
            _terraform(),
            re.S,
        )
    )

    assert set(CANARY_PROJECTS) <= slugs


def test_python_servers_say_they_keep_running_and_jobs_do_not() -> None:
    """``long_running`` is what makes a service send a canary and check in while it lives."""
    python_servers = {
        name.removeprefix("jupiter-")
        for name in _python_services()
        if name.removeprefix("jupiter-") in _web_services()
    }
    long_running: set[str] = set()
    for entrypoint in (_ROOT / "src").glob("**/jupiter.py"):
        for call in re.findall(
            r"SentryTelemetry\((.*?)\n\s*\)\n", entrypoint.read_text(), re.S
        ):
            if "long_running=True" in call:
                (service,) = re.findall(r'service="([\w-]+)"', call)
                long_running.add(service)

    assert long_running == python_servers


def test_every_key_has_a_rate_limit() -> None:
    """A loop on an error, or a posted-to public DSN, must not spend the month in an hour."""
    block = re.search(r'resource "sentry_key" "main" \{(.*?)\n\}', _terraform(), re.S)
    assert block is not None

    assert "rate_limit_window" in block.group(1)
    assert "rate_limit_count" in block.group(1)


def test_every_project_tells_someone_about_a_new_issue_but_not_about_the_canary() -> (
    None
):
    """The canary is re-sent on purpose at each deploy, and is no reason to write to anyone."""
    block = re.search(
        r'resource "sentry_issue_alert" "new_or_back" \{(.*?)\n\}', _terraform(), re.S
    )
    assert block is not None

    assert "for_each = local.sentry_projects" in block.group(1)
    assert "first_seen_event" in block.group(1)
    assert re.search(r'key\s*=\s*"canary"\s*match\s*=\s*"NOT_SET"', block.group(1))
    assert "notify_email" in block.group(1)


def test_the_user_count_alert_is_for_the_programs_users_reach() -> None:
    """Those are the servers that keep running: the web API, the API, the MCP and both web apps."""
    block = re.search(r"sentry_user_facing = toset\(\[(.*?)\]\)", _terraform(), re.S)
    assert block is not None

    # The webhooks service is reached by Stripe, not by users, and carries no
    # user, so a count of users would never see it.
    assert set(re.findall(r'"([\w-]+)"', block.group(1))) == {
        f"jupiter-{service}" for service in _web_services() - {"webhooks"}
    }
    alert = re.search(
        r'resource "sentry_issue_alert" "many_users" \{(.*?)\n\}', _terraform(), re.S
    )
    assert alert is not None
    assert "sentry_user_facing" in alert.group(1)
    assert "event_unique_user_frequency" in alert.group(1)


def test_the_web_apps_send_their_source_maps_with_a_token_that_is_a_build_secret() -> (
    None
):
    """A deployed bundle is minified; without its maps an issue's stack is `index-Dk3f.js:1:48211`."""
    for name in _node_services():
        short = name.removeprefix("jupiter-")
        dockerfile = (_ROOT / "src" / short / "Dockerfile").read_text()
        vite = (_ROOT / "src" / short / "vite.config.mts").read_text()
        service = next(s for s in _render()["services"] if s["name"] == name)

        assert "--mount=type=secret,id=SENTRY_AUTH_TOKEN" in dockerfile, name
        assert "build-with-source-maps.sh" in dockerfile, name
        assert 'process.env.SENTRY_AUTH_TOKEN ? "hidden" : false' in vite, name
        assert {"key": "SENTRY_AUTH_TOKEN", "sync": False} in service["envVars"], name


def _uptime_checks() -> dict[str, str]:
    """The URL each key of ``local.sentry_uptime_checks`` is asked at."""
    block = re.search(r"sentry_uptime_checks = \{(.*?)\n  \}", _terraform(), re.S)
    assert block is not None
    return dict(re.findall(r'"([\w-]+)"\s*=\s*"([^"]+)"', block.group(1)))


def test_every_public_service_has_an_uptime_check_on_its_own_domain_and_health_path() -> (
    None
):
    """The heartbeats prove a process can send out; only a request from outside proves it can be reached."""
    expected: dict[str, str] = {}
    for service in _render()["services"]:
        if service["type"] != "web" or service["name"] not in _reporting_services():
            continue
        (domain,) = service["domains"]
        expected[service["name"]] = f"https://{domain}{service['healthCheckPath']}"

    assert _uptime_checks() == expected


def test_uptime_checks_belong_to_the_projects_of_their_services_and_are_told() -> None:
    """A check that fails is an issue in its service's project, which the alert tells."""
    assert set(_uptime_checks()) <= set(_sentry_projects_by_service())
    block = re.search(
        r'resource "sentry_uptime_monitor" "healthz" \{(.*?)\n\}', _terraform(), re.S
    )
    assert block is not None

    assert "for_each = local.sentry_uptime_checks" in block.group(1)
    assert "local.sentry_projects[each.key].slug" in block.group(1)
    # An issue a monitor opens is not the canary, so the alert on new issues tells it.
    assert "canary" not in block.group(1)


def test_the_provider_has_the_uptime_monitor() -> None:
    """The resource first appears in 0.15.0; an older pin would fail the plan."""
    match = re.search(
        r'source\s*=\s*"jianyuan/sentry"\s*version\s*=\s*"(\d+)\.(\d+)\.(\d+)"',
        _terraform(),
    )
    assert match is not None

    assert tuple(int(part) for part in match.groups()) >= (0, 15, 0)


def test_every_entrypoint_tells_sentry_its_universe() -> None:
    """The universe is a tag on every event, so it must not be left out of one."""
    entrypoints = [
        entrypoint
        for entrypoint in (_ROOT / "src").glob("**/jupiter.py")
        if "SentryTelemetry(" in entrypoint.read_text()
    ]

    assert len(entrypoints) >= 15
    for entrypoint in entrypoints:
        assert (
            "universe=str(global_properties.universe)" in entrypoint.read_text()
        ), entrypoint

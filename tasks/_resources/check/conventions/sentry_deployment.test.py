"""Tests that every deployed service can report to its own Sentry project.

Services went missing from Sentry for two reasons that no code test can see: a
service on Render that never set ``TELEMETRY`` and so ran on ``local``, and one
``SENTRY_DSN`` shared by all of them. These read ``render.yaml``, the Terraform,
the Dockerfiles and the entrypoints and check that they agree (ADR 0026).
"""

import re
from pathlib import Path
from typing import Any, Final

import yaml  # type: ignore[import-untyped]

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


def _canary_projects() -> set[str]:
    """The projects ``mise run infra:check-sentry`` looks for a canary in."""
    script = (_ROOT / "tasks" / "infra" / "check-sentry.sh").read_text()
    (projects,) = re.findall(r"^PROJECTS=\((.+)\)$", script, re.M)
    return set(projects.split())


def test_the_canary_check_covers_exactly_the_services_that_keep_running() -> None:
    """A cron job proves itself with check-ins; a server needs a canary to be checked."""
    assert _canary_projects() == _web_services()


def test_every_canary_project_exists_in_terraform_with_its_slug() -> None:
    """The check looks a project up by slug, so a renamed one would make it fail."""
    slugs = set(
        re.findall(
            r'resource "sentry_project" "\w+" \{.*?slug\s*= "([\w-]+)"',
            _terraform(),
            re.S,
        )
    )

    assert _canary_projects() <= slugs


def _long_running_telemetry() -> dict[str, tuple[Path, str]]:
    """By service, the directory of each program that keeps running, and how it sets up its telemetry."""
    found: dict[str, tuple[Path, str]] = {}
    for entrypoint in (_ROOT / "src").glob("**/jupiter.py"):
        for call in re.findall(
            r"JupiterSentryTelemetry\((.*?)\n\s*\)\n", entrypoint.read_text(), re.S
        ):
            if "long_running=True" in call:
                (service,) = re.findall(r'service="([\w-]+)"', call)
                directory = next(
                    d for d in entrypoint.parents if (d / "Config.project").exists()
                )
                found[service] = (directory, call)
    return found


def test_python_servers_say_they_keep_running_and_jobs_do_not() -> None:
    """``long_running`` is what makes a service send a canary and check in while it lives."""
    python_servers = {
        name.removeprefix("jupiter-")
        for name in _python_services()
        if name.removeprefix("jupiter-") in _web_services()
    }
    assert set(_long_running_telemetry()) == python_servers


def test_every_python_server_is_told_how_much_to_trace_by_its_config() -> None:
    """Left out, the rate is zero, and the service would trace nothing without a word."""
    for service, (directory, call) in _long_running_telemetry().items():
        assert (
            "traces_sample_rate=service_properties.sentry_traces_sample_rate" in call
        ), service
        (default,) = re.findall(
            r"^SENTRY_TRACES_SAMPLE_RATE=(.+)$",
            (directory / "Config.project").read_text(),
            re.M,
        )
        # Few requests, so the quota stays small.
        assert 0.0 < float(default) <= 0.05, service


def test_the_services_that_call_the_webapi_pass_the_trace_on_to_it_alone() -> None:
    """Any other host would learn our trace ids and the release."""
    for service, (_, call) in _long_running_telemetry().items():
        targets = re.findall(r"trace_propagation_targets=(.+),\n?", call + "\n")
        assert targets == (
            [] if service == "webapi-srv" else ["(service_properties.webapi_url,)"]
        ), service


def test_no_key_has_a_rate_limit() -> None:
    """Sentry's plan does not include them, and drops them in a way that breaks the apply."""
    block = re.search(r'resource "sentry_key" "main" \{(.*?)\n\}', _terraform(), re.S)
    assert block is not None

    assert "rate_limit" not in block.group(1)


def test_every_project_tells_someone_about_a_new_issue_but_not_about_the_canary() -> (
    None
):
    """The canary is re-sent on purpose at each deploy, and is no reason to write to anyone."""
    block = re.search(
        r'resource "sentry_alert" "new_or_back" \{(.*?)\n\}', _terraform(), re.S
    )
    assert block is not None

    assert "for_each = local.sentry_projects" in block.group(1)
    assert "first_seen_event" in block.group(1)
    assert re.search(r'key\s*=\s*"canary"\s*match\s*=\s*"ns"', block.group(1))
    assert "email = {" in block.group(1)
    assert "sentry_project_issue_stream_monitor.main[each.key].id" in block.group(1)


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
        r'resource "sentry_alert" "many_users" \{(.*?)\n\}', _terraform(), re.S
    )
    assert alert is not None
    assert "sentry_user_facing" in alert.group(1)
    # Sentry refuses a count as a trigger.
    _, filters = alert.group(1).split("trigger_conditions = []")
    assert "event_unique_user_frequency_count" in filters


def test_the_web_apps_images_are_built_with_no_secret_and_no_maps() -> None:
    """The image only packages the app: no token, no maps, nothing sent, nothing tied to the platform."""
    for name in _node_services():
        short = name.removeprefix("jupiter-")
        dockerfile = (_ROOT / "src" / short / "Dockerfile").read_text()
        vite = (_ROOT / "src" / short / "vite.config.mts").read_text()
        service = next(s for s in _render()["services"] if s["name"] == name)

        assert "--mount=type=secret" not in dockerfile, name
        assert "BUILD_SOURCE_MAPS" not in dockerfile, name
        assert "\nRUN pnpm exec react-router build\n" in dockerfile, name
        assert (
            'sourcemap: process.env.BUILD_SOURCE_MAPS === "hidden" ? "hidden" : false'
            in vite
        ), name
        assert all(var.get("key") != "SENTRY_AUTH_TOKEN" for var in service["envVars"])


def _vite_base(short: str) -> str:
    """Where an app serves its client files from: Vite's `base` for a build."""
    vite = (_ROOT / "src" / short / "vite.config.mts").read_text()
    base = re.search(r'^\s*base:[^\n]*?"(/[^"]*)"', vite, re.M)
    return "/" if base is None else base.group(1)


def test_ci_sends_the_maps_of_every_web_app_from_where_it_serves_them() -> None:
    """A map is found by the URL its file is loaded from, so the base has to be the app's."""
    build = (_ROOT / "tasks" / "build" / "web-source-maps.sh").read_text()
    upload = (
        _ROOT / "tasks" / "release" / "continuous" / "upload-sourcemaps.sh"
    ).read_text()
    built = set(re.search(r"^for app in ([\w -]+); do$", build, re.M).group(1).split())  # type: ignore[union-attr]
    uploaded = dict(re.findall(r'^\s+"([\w-]+) (/[^"]*)"$', upload, re.M))
    services = {name.removeprefix("jupiter-") for name in _node_services()}

    assert built == services
    assert uploaded == {short: _vite_base(short) for short in services}
    assert "BUILD_SOURCE_MAPS=hidden pnpm exec react-router build" in build


def test_ci_sends_the_web_source_maps_on_every_push_with_the_repositorys_token() -> (
    None
):
    """Previews deploy from every pushed branch too, and each needs its maps."""
    workflow = yaml.safe_load(
        (_ROOT / ".github" / "workflows" / "develop.yml").read_text()
    )
    job = workflow["jobs"]["web-source-maps"]
    runs = [step.get("run") for step in job["steps"]]
    upload = next(
        step
        for step in job["steps"]
        if "mise run release:continuous:upload-sourcemaps" in step.get("run", "")
    )

    assert runs.index("mise run build:web-source-maps") < runs.index(upload["run"])
    # The tasks source this file last, so a token only in the environment is lost.
    assert ">> secrets/Config.secrets" in upload["run"]
    assert upload["env"] == {
        "SENTRY_AUTH_TOKEN": "${{ secrets.SENTRY_AUTH_TOKEN }}"  # nosec B105
    }
    assert "if" not in job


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
    # The landing page and the docs are static sites, with no code to report and
    # no health path, so their home pages are asked on their first domains.
    for name in ("jupiter-landing", "jupiter-docs"):
        (site,) = [s for s in _render()["services"] if s["name"] == name]
        expected[name] = f"https://{site['domains'][0]}/"

    assert _uptime_checks() == expected


def test_uptime_checks_belong_to_the_projects_of_their_services_and_are_told() -> None:
    """A check that fails is an issue in its service's project, which the alert tells."""
    assert set(_uptime_checks()) <= set(_sentry_projects_by_service())
    block = re.search(
        r'resource "sentry_uptime_monitor" "healthz" \{(.*?)\n\}', _terraform(), re.S
    )
    assert block is not None

    assert "in local.sentry_uptime_checks :" in block.group(1)
    assert "contains(local.sentry_uptime_enabled, name)" in block.group(1)
    # Sentry does not heed it for a new monitor, and the apply then fails.
    assert not re.search(r"^\s*enabled\s*=", block.group(1), re.M)
    assert "local.sentry_projects[each.key].slug" in block.group(1)
    # An issue a monitor opens is not the canary, so the alert on new issues tells it.
    assert "canary" not in block.group(1)


def test_only_the_uptime_checks_the_plan_includes_are_made() -> None:
    """Sentry's plan includes one, and turns off any over it, which breaks the apply."""
    enabled = re.search(r"sentry_uptime_enabled = toset\(\[(.*?)\]\)", _terraform())
    assert enabled is not None

    names = re.findall(r'"([\w-]+)"', enabled.group(1))
    assert len(names) == 1
    assert set(names) <= set(_uptime_checks())


def test_the_provider_has_the_resources_used() -> None:
    """An alert with no trigger, as the one on a count of users, needs 0.15.2; an older pin would fail the plan."""
    match = re.search(
        r'source\s*=\s*"jianyuan/sentry"\s*version\s*=\s*"(\d+)\.(\d+)\.(\d+)"',
        _terraform(),
    )
    assert match is not None

    assert tuple(int(part) for part in match.groups()) >= (0, 15, 2)


def test_every_entrypoint_reports_through_jupiter_sentry_telemetry() -> None:
    """``JupiterSentryTelemetry`` sets the universe and instance tags, so none is left out."""
    entrypoints = list((_ROOT / "src").glob("**/jupiter.py"))
    using = [e for e in entrypoints if "JupiterSentryTelemetry(" in e.read_text()]

    assert len(using) >= 15
    for entrypoint in entrypoints:
        assert not re.search(
            r"(?<!Jupiter)SentryTelemetry\(", entrypoint.read_text()
        ), entrypoint

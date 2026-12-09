"""Tests that every deployed Python service can report to its own Sentry project.

Services went missing from Sentry for two reasons that no code test can see: a
service on Render that never set ``TELEMETRY`` and so ran on ``local``, and one
``SENTRY_DSN`` shared by all of them. These read ``render.yaml``, the Terraform
and the entrypoints and check that they agree (ADR 0025).
"""

import re
from pathlib import Path
from typing import Any, Final

import yaml

_ROOT: Final[Path] = next(
    parent
    for parent in Path(__file__).resolve().parents
    if (parent / "render.yaml").exists()
)
_PYTHON_DOCKERFILE: Final[re.Pattern[str]] = re.compile(r"^\./src/(webapi|api|mcp)/")


def _render() -> dict[str, Any]:  # type: ignore[explicit-any]
    """The blueprint."""
    return yaml.safe_load((_ROOT / "render.yaml").read_text())  # type: ignore[no-any-return]


def _python_services() -> dict[str, list[dict[str, Any]]]:  # type: ignore[explicit-any]
    """The env vars of each Python service on Render, by service name."""
    return {
        service["name"]: service.get("envVars", [])
        for service in _render()["services"]
        if _PYTHON_DOCKERFILE.match(service.get("dockerfilePath", ""))
    }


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


def test_every_python_service_reports_to_sentry_in_production() -> None:
    """Either through the shared config group or on its own, never by default."""
    config_group = {e["key"]: e for e in _group("jupiter-webapi-config")}
    for name, env_vars in _python_services().items():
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


def test_every_python_service_has_a_dsn_of_its_own() -> None:
    """One DSN per service, set on the service, and none shared through a group."""
    for name, env_vars in _python_services().items():
        dsns = [e for e in env_vars if e.get("key") == "SENTRY_DSN"]
        assert len(dsns) == 1, f"{name} needs exactly one SENTRY_DSN of its own"
        assert dsns[0].get("sync") is False, name

    for group in _render()["envVarGroups"]:
        assert "SENTRY_DSN" not in {e["key"] for e in group["envVars"]}, group["name"]


def test_every_python_service_has_a_sentry_project_and_dsn_in_terraform() -> None:
    """The DSN a service is told to use exists, in a project declared for it."""
    projects = _sentry_projects_by_service()
    declared = set(re.findall(r'resource "sentry_project" "(\w+)"', _terraform()))

    for name in _python_services():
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

"""Tests for the webhooks service's configuration."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import dotenv
import pytest
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.webhooks.config import (
    JupiterWebhooksPorts,
    JupiterWebhooksProperties,
    JupiterWebhooksService,
    build_webhooks_properties,
)


def _record_loads(loaded: list[Path]) -> Callable[[Path, bool], bool]:
    """A `load_dotenv` that says which file it was given, and loads nothing."""

    def _load_dotenv(dotenv_path: Path, verbose: bool) -> bool:
        loaded.append(dotenv_path)
        return True

    return _load_dotenv


def test_the_properties_come_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After the service's Config.project, the nearest one up from its code."""
    loaded: list[Path] = []
    monkeypatch.setattr(dotenv, "load_dotenv", _record_loads(loaded))
    monkeypatch.setenv("HOST", "127.0.0.1")
    monkeypatch.setenv("PORT", "8030")
    monkeypatch.setenv("SENTRY_DSN", "https://sentry.test/2")
    monkeypatch.setenv("SENTRY_TRACES_SAMPLE_RATE", "0.5")
    monkeypatch.setenv("WEBAPI_SERVER_HOST", "webapi.test")
    monkeypatch.setenv("WEBAPI_SERVER_PORT", "8010")

    assert build_webhooks_properties() == JupiterWebhooksProperties(
        host="127.0.0.1",
        port=8030,
        sentry_dsn="https://sentry.test/2",
        sentry_traces_sample_rate=0.5,
        webapi_url="http://webapi.test:8010",
    )
    assert loaded == [Path("src/webhooks/Config.project")]


def test_the_service_describes_itself_from_the_config() -> None:
    global_properties = make_global_properties()
    service = JupiterWebhooksService.build(
        JupiterWebhooksPorts(webapi_client=cast(Any, SimpleNamespace(client=None))),
        global_properties,
        JupiterWebhooksProperties(
            host="127.0.0.1",
            port=8030,
            sentry_dsn="",
            sentry_traces_sample_rate=0.0,
            webapi_url="http://webapi.test",
        ),
    )

    assert service.description == "The Jupiter webhooks service"
    assert service.version == str(global_properties.version)
    assert (service.host, service.port) == ("127.0.0.1", 8030)

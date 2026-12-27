"""Tests for the API's configuration: its properties, routes and gateway."""

from pathlib import Path
from typing import cast

import dotenv
import httpx2
import pytest
from fastapi import Response
from jupiter.api.config import (
    JupiterApiGatewayMethod,
    JupiterApiPorts,
    JupiterApiProperties,
    JupiterApiResource,
    JupiterApiService,
    build_api_properties,
)
from jupiter.api.headers import FRONTDOOR_HEADER, TRACE_ID_HEADER, VERSION_HEADER
from jupiter.api.webapi_client import WebApiClient
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.time_provider import CronRunTimeProvider, PerRequestTimeProvider
from jupiter_webapi_client import Client
from jupiter_webapi_client.api.api_key.a_pi_key_exchange import (
    asyncio_detailed as api_key_exchange,
)

_ENV = {
    "HOST": "0.0.0.0",  # nosec B104 - a value the test reads back
    "PORT": "8020",
    "SENTRY_DSN": "https://sentry.test/1",
    "SENTRY_TRACES_SAMPLE_RATE": "0.25",
    "WEBAPI_SERVER_HOST": "webapi.test",
    "WEBAPI_SERVER_PORT": "8010",
}


@pytest.fixture()
def loaded_configs(monkeypatch: pytest.MonkeyPatch) -> list[Path]:
    """The config files the properties load, which the test does not apply."""
    loaded: list[Path] = []

    def _load_dotenv(dotenv_path: Path, verbose: bool) -> bool:
        loaded.append(dotenv_path)
        return True

    monkeypatch.setattr(dotenv, "load_dotenv", _load_dotenv)
    for name, value in _ENV.items():
        monkeypatch.setenv(name, value)
    return loaded


def test_the_properties_come_from_the_environment(
    loaded_configs: list[Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    """After the service's Config.project, the nearest one up from its code."""
    monkeypatch.setenv("MOUNT_PATH", "/api")

    properties = build_api_properties()

    assert properties == JupiterApiProperties(
        host="0.0.0.0",  # nosec B104
        port=8020,
        sentry_dsn="https://sentry.test/1",
        sentry_traces_sample_rate=0.25,
        webapi_url="http://webapi.test:8010",
        mount_path="/api",
    )
    assert loaded_configs == [Path("src/api/Config.project")]


@pytest.mark.parametrize("mount_path", [None, ""])
def test_with_no_mount_path_the_api_is_at_the_root(
    loaded_configs: list[Path],
    monkeypatch: pytest.MonkeyPatch,
    mount_path: str | None,
) -> None:
    if mount_path is None:
        monkeypatch.delenv("MOUNT_PATH", raising=False)
    else:
        monkeypatch.setenv("MOUNT_PATH", mount_path)

    assert build_api_properties().mount_path == "/"


def _properties(mount_path: str = "/api") -> JupiterApiProperties:
    return JupiterApiProperties(
        host="localhost",
        port=8020,
        sentry_dsn="",
        sentry_traces_sample_rate=0.0,
        webapi_url="http://webapi.test",
        mount_path=mount_path,
    )


def _ports(handler: httpx2.MockTransport | None = None) -> JupiterApiPorts:
    webapi_client = WebApiClient(make_global_properties(), "http://webapi.test")
    if handler is not None:
        webapi_client.client = Client(
            base_url="http://webapi.test", httpx_args={"transport": handler}
        )
    return JupiterApiPorts(webapi_client=webapi_client)


def test_a_resource_is_under_the_mount_path_and_the_major_version() -> None:
    global_properties = make_global_properties()
    resource = JupiterApiResource.build("big-plans")(
        _ports(), global_properties, _properties()
    )

    assert resource._build_final_api_path("/big-plans") == (
        f"/api/v{global_properties.version.major_version}/big-plans"
    )


def _service(mount_path: str = "/api") -> JupiterApiService:
    return JupiterApiService.build(
        _ports(),
        make_global_properties(),
        _properties(mount_path),
        PerRequestTimeProvider(),
        CronRunTimeProvider(),
    )


def test_the_service_describes_itself_from_the_config() -> None:
    service = _service()
    global_properties = make_global_properties()

    assert service.description == global_properties.description
    assert service.version == str(global_properties.version)
    assert (service.host, service.port) == ("localhost", 8020)
    assert service.is_live is False


def test_the_services_own_routes_are_under_the_mount_path() -> None:
    service = _service("/api")

    assert service.healthz_route == "/api/healthz"
    assert service.openapi_json_route == "/api/openapi.json"
    assert service.openapi_docs_route == "/api/docs"
    assert service.openapi_redoc_route == "/api/redoc"


def test_every_answer_says_which_instance_gave_it() -> None:
    response = Response()

    _service().add_headers_to_response(response)

    assert response.headers[VERSION_HEADER] == str(make_global_properties().version)


def _gateway(
    transport: httpx2.MockTransport | None = None,
) -> JupiterApiGatewayMethod:  # type: ignore[type-arg]
    return cast(
        JupiterApiGatewayMethod,  # type: ignore[type-arg]
        JupiterApiGatewayMethod.post(api_key_exchange)(  # type: ignore[var-annotated]
            _ports(transport), make_global_properties(), _properties()
        ),
    )


def test_the_gateway_calls_the_webapi_as_the_caller_from_the_api() -> None:
    """With the caller's token, the API's front door and the request's trace."""
    trace_id = TraceId.new()

    client = _gateway().get_authenticated_client(trace_id, "the-token")

    assert client.token == "the-token"  # nosec B105 - not a real secret
    assert client._base_url == "http://webapi.test"
    assert client._headers[FRONTDOOR_HEADER].endswith(":api:api:api")
    assert client._headers[TRACE_ID_HEADER] == trace_id.the_trace_id


async def test_an_api_key_is_exchanged_for_a_token() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/api-key-exchange"
        return httpx2.Response(
            200,
            json={"auth_token_ext": "a-token"},  # nosec B105 - not a real secret
        )  # nosec B105 - not a real secret

    assert await _gateway(httpx2.MockTransport(_answer))._do_key_exchange("k") == (
        "a-token"
    )


async def test_a_key_the_webapi_refuses_is_unauthorized() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(
            401, json={"reason": "No such key", "detail": "No such key"}
        )

    answer = await _gateway(httpx2.MockTransport(_answer))._do_key_exchange("k")

    assert isinstance(answer, Response)
    assert answer.status_code == 401
    assert answer.body == b"No such key"

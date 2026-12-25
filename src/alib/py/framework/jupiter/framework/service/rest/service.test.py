"""Tests for the rest service."""

import asyncio
import json
from typing import Any, Final

import pytest
import uvicorn
from fastapi.routing import APIRoute
from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.service.rest.method import RestMethod
from jupiter.framework.service.rest.resource import RestResource
from jupiter.framework.service.rest.service import RestService
from jupiter.framework.telemetry.log_context import current_log_context
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from jupiter.framework.time_provider import CronRunTimeProvider, PerRequestTimeProvider
from starlette.requests import Request
from starlette.responses import Response
from starlette.testclient import TestClient

_TRACE: Final[str] = "aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"


async def _endpoint(request: Request) -> Response:
    _ = request
    return Response(json.dumps(current_log_context()))


def test_the_trace_id_middleware_binds_it_and_hands_it_to_the_request() -> None:
    """The handler logs under the client's trace and can read it off the request."""
    request = Request(
        {
            "type": "http",
            "headers": [(TRACE_ID_HEADER.lower().encode(), _TRACE.encode())],
            "method": "GET",
            "path": "/",
        }
    )

    response = asyncio.run(
        RestService._trace_id_middleware(
            None,  # type: ignore[arg-type]
            request,
            _endpoint,  # type: ignore[arg-type]
        )
    )

    assert json.loads(response.body) == {"trace_id": _TRACE}
    assert request.state.trace_id == TraceId(_TRACE)
    assert current_log_context() == {}


class _Echo(RestMethod[SamplePorts, SampleGlobalProperties, SampleServiceProperties]):
    """Answers with the trace of its request and the time of the request."""

    time_provider: PerRequestTimeProvider

    async def execute(self, request: Request) -> Response:
        return Response(
            json.dumps(
                {
                    "trace_id": request.state.trace_id.the_trace_id,
                    "log": current_log_context(),
                    "has_time": _Echo.time_provider.get_current_time() is not None,
                }
            )
        )

    def _description(self) -> str:
        return "Echo"

    def get_openapi_components(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {"Echo": {"type": "object"}}

    def get_openapi_path(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {"get": {"summary": "Echo"}}


class _Echoes(
    RestResource[SamplePorts, SampleGlobalProperties, SampleServiceProperties]
):
    """The echoes, under `/v1`."""

    def _build_final_api_path(self, path: str) -> str:
        return f"/v1{path}"


class _Service(
    RestService[SamplePorts, SampleGlobalProperties, SampleServiceProperties]
):
    """A service that says who it is in a header."""

    @property
    def description(self) -> str:
        return "Echoes"

    @property
    def version(self) -> str:
        return "3"

    @property
    def host(self) -> str:
        return "127.0.0.1"

    @property
    def port(self) -> int:
        return 0

    @property
    def is_live(self) -> bool:
        return False

    def add_headers_to_response(self, response: Response) -> None:
        response.headers["X-Echoes-Version"] = self.version


def _service() -> _Service:
    request_time_provider = PerRequestTimeProvider()
    _Echo.time_provider = request_time_provider
    return _Service.build(
        SamplePorts(),
        SampleGlobalProperties(),
        SampleServiceProperties(),
        request_time_provider,
        CronRunTimeProvider(),
        _Echoes.build("echoes", _Echo.build("GET")),
    )


def test_the_service_is_healthy() -> None:
    with TestClient(_service()._fast_app) as client:
        assert client.get("/healthz").status_code == 200


def test_the_service_documents_its_resources() -> None:
    """Under bearer auth, with their own components and paths, named for their routes."""
    with TestClient(_service()._fast_app) as client:
        schema = client.get("/openapi.json").json()

    assert schema["info"] == {
        "title": "Echoes",
        "version": "3",
        "description": "Echoes",
    }
    assert schema["components"]["securitySchemes"]["BearerAuth"]["scheme"] == "bearer"
    assert schema["components"]["schemas"] == {"Echo": {"type": "object"}}
    assert list(schema["paths"]) == ["/v1/echoes"]


def test_the_routes_are_named_for_their_handlers() -> None:
    route = next(
        route
        for route in _service()._fast_app.routes
        if isinstance(route, APIRoute) and route.path == "/healthz"
    )

    assert _service()._custom_generate_unique_id(route) == "healthz"


async def test_running_serves_the_app_with_its_middleware(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Each request has a time and a trace, and each answer the service's headers."""
    served: list[uvicorn.Config] = []

    async def _serve(server: uvicorn.Server) -> None:
        served.append(server.config)

    monkeypatch.setattr(uvicorn.Server, "serve", _serve)
    service = _service()
    app = service._fast_app

    await service.run()

    (config,) = served
    assert config.app is app
    assert (config.host, config.port) == ("127.0.0.1", 0)
    assert config.log_config is None
    with TestClient(service._fast_app) as client:  # type: ignore[arg-type]
        response = client.get("/v1/echoes", headers={TRACE_ID_HEADER: _TRACE})
    assert response.headers["X-Echoes-Version"] == "3"
    assert response.json() == {
        "trace_id": _TRACE,
        "log": {"trace_id": _TRACE},
        "has_time": True,
    }


class _MountedService(_Service):
    """A service under a path of its own, still healthy at the default route."""

    @property
    def healthz_route(self) -> str:
        return "/echoes/healthz"


def test_a_mounted_service_is_healthy_at_its_route_and_the_default() -> None:
    service = _MountedService.build(
        SamplePorts(),
        SampleGlobalProperties(),
        SampleServiceProperties(),
        PerRequestTimeProvider(),
        CronRunTimeProvider(),
    )

    with TestClient(service._fast_app) as client:
        assert client.get("/echoes/healthz").status_code == 200
        assert client.get("/healthz").status_code == 200

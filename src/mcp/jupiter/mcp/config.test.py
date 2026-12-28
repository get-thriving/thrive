"""Tests for the MCP service's configuration and its tools."""

import asyncio
from http import HTTPStatus
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import dotenv
import httpx
import httpx2
import pytest
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.service.mcp.oauth_token_error import OAuthTokenError
from jupiter.framework.service.mcp.oauth_tokens import OAuthTokens
from jupiter.framework.service.mcp.service import McpService
from jupiter.framework.service.rest.api_gateway_method import (
    _extract_types_from_api_call,
)
from jupiter.mcp.config import (
    JupiterMcpPorts,
    JupiterMcpProperties,
    JupiterMcpResource,
    JupiterMcpService,
    JupiterMcpTool,
    build_mcp_properties,
    required_url_from_env,
)
from jupiter.mcp.headers import FRONTDOOR_HEADER, TRACE_ID_HEADER
from jupiter.mcp.webapi_client import WebApiClient
from jupiter_webapi_client import Client
from jupiter_webapi_client.api.todo.todo_task_load import (
    asyncio_detailed as todo_task_load,
)
from jupiter_webapi_client.api.todo.todo_task_update import (
    asyncio_detailed as todo_task_update,
)
from jupiter_webapi_client.api.working_mem.working_mem_load_current import (
    asyncio_detailed as working_mem_load_current,
)
from jupiter_webapi_client.models.error_detail_item import ErrorDetailItem
from jupiter_webapi_client.models.error_response import ErrorResponse
from jupiter_webapi_client.types import Unset

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError, UnexpectedToolError


def _record_loads(loaded: list[Path]) -> Callable[[Path, bool], bool]:
    """A `load_dotenv` that says which file it was given, and loads nothing."""

    def _load_dotenv(dotenv_path: Path, verbose: bool) -> bool:
        loaded.append(dotenv_path)
        return True

    return _load_dotenv


def test_a_set_url_is_returned_without_a_trailing_slash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("SOME_URL", "https://mcp.example.com/")
    assert required_url_from_env("SOME_URL") == "https://mcp.example.com"


def test_a_missing_url_fails_at_startup_naming_the_variable(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("SOME_URL", raising=False)
    with pytest.raises(Exception, match="SOME_URL is required"):
        required_url_from_env("SOME_URL")


def test_an_empty_url_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOME_URL", "")
    with pytest.raises(Exception, match="SOME_URL is required"):
        required_url_from_env("SOME_URL")


@pytest.mark.parametrize(
    "raw", ["mcp.example.com", "ftp://mcp.example.com", "https://"]
)
def test_a_value_that_is_not_an_http_url_fails_at_startup(
    monkeypatch: pytest.MonkeyPatch, raw: str
) -> None:
    monkeypatch.setenv("SOME_URL", raw)
    with pytest.raises(Exception, match="not an http"):
        required_url_from_env("SOME_URL")


class _FakeTool(JupiterMcpTool[Any, Any, Any]):  # type: ignore[explicit-any]
    """A Jupiter tool that needs no running WebAPI to get a client."""

    def get_authenticated_client(  # type: ignore[explicit-any, override]
        self, ports: Any, trace_id: object, token: str
    ) -> Any:
        return object()


class _FakeService(McpService[Any, Any, Any]):  # type: ignore[explicit-any]
    description = "test"  # type: ignore[assignment]
    version = "0"  # type: ignore[assignment]
    host = "localhost"  # type: ignore[assignment]
    port = 0  # type: ignore[assignment]
    public_url = "http://mcp.test"  # type: ignore[assignment]
    consent_url = "http://webui.test/consent"  # type: ignore[assignment]

    async def _do_key_exchange(self, key_str: str) -> str | None:
        return key_str

    async def _do_code_exchange(
        self,
        code: str,
        code_verifier: str,
        client_id: str,
        redirect_uri: str,
        resource: str,
    ) -> OAuthTokens:
        raise NotImplementedError

    async def _do_refresh(self, refresh_token: str, client_id: str) -> OAuthTokens:
        raise NotImplementedError


def _ok() -> Any:  # type: ignore[explicit-any]
    return SimpleNamespace(status_code=SimpleNamespace(is_success=True), parsed=None)


def _tool_builder(
    respond: Callable[[dict[str, Any]], Any],  # type: ignore[explicit-any]
) -> Callable[[Any, Any, Any], _FakeTool]:  # type: ignore[explicit-any]
    async def fake_call(client: object, body: Any) -> Any:  # type: ignore[explicit-any]
        return respond(body.to_dict())

    args, result = _extract_types_from_api_call(todo_task_update, Unset, ErrorResponse)

    def build_it(
        ports: Any, global_properties: Any, service_properties: Any
    ) -> _FakeTool:  # type: ignore[explicit-any]
        return _FakeTool(
            "update-todo", "Update", args, result, fake_call, global_properties
        )

    return build_it


def _server(
    respond: Callable[[dict[str, Any]], Any],  # type: ignore[explicit-any]
    signed_in: bool = True,
) -> MCPServer:
    """Build a real MCP service with an ``update-todo`` tool answered by ``respond``.

    The service has an auth token for the call unless ``signed_in`` is false.
    """
    service = _FakeService.build(
        object(),
        SimpleNamespace(),
        SimpleNamespace(),
        _tool_builder(respond),
    )
    service._auth_token_var.set("an-auth-token" if signed_in else None)
    return service._mcp_server


def _error(
    status: HTTPStatus, reason: str, detail: Any
) -> Callable[[dict[str, Any]], Any]:  # type: ignore[explicit-any]
    return lambda _body: SimpleNamespace(
        status_code=status,
        parsed=ErrorResponse(reason=reason, detail=detail),
        content=b"",
    )


def _call(server: MCPServer, **arguments: Any) -> None:  # type: ignore[explicit-any]
    asyncio.run(server.call_tool("update-todo", {"ref_id": "1", **arguments}))


def test_only_ref_id_is_required() -> None:
    tool = asyncio.run(_server(lambda _b: _ok()).list_tools())[0]
    assert tool.input_schema["required"] == ["ref_id"]
    assert tool.input_schema["properties"]["name"]["type"] == "string"
    assert {"type": "null"} in tool.input_schema["properties"]["due_date"]["anyOf"]


def test_provided_field_changes_and_omitted_fields_do_not() -> None:
    captured: dict[str, Any] = {}  # type: ignore[explicit-any]

    def respond(body: dict[str, Any]) -> Any:  # type: ignore[explicit-any]
        captured.update(body)
        return _ok()

    _call(_server(respond), name="New")
    assert captured["name"] == {"should_change": True, "value": "New"}
    assert captured["due_date"] == {"should_change": False}


def test_explicit_null_clears_a_nullable_field() -> None:
    captured: dict[str, Any] = {}  # type: ignore[explicit-any]

    def respond(body: dict[str, Any]) -> Any:  # type: ignore[explicit-any]
        captured.update(body)
        return _ok()

    _call(_server(respond), due_date=None)
    assert captured["due_date"] == {"should_change": True, "value": None}


def test_invalid_value_is_a_tool_error_naming_the_problem() -> None:
    server = _server(lambda _b: _ok())
    with pytest.raises(ToolError, match="Invalid arguments") as err:
        _call(server, status="not-a-status")
    assert not isinstance(err.value, UnexpectedToolError)


def test_webapi_error_is_a_tool_error_carrying_the_response() -> None:
    items = [
        ErrorDetailItem(loc=["body", "name"], msg="too long", type_="value_error"),
        ErrorDetailItem(loc=["body", "due_date"], msg="bad date", type_="value_error"),
    ]
    server = _server(_error(HTTPStatus.UNPROCESSABLE_ENTITY, "Invalid input", items))
    with pytest.raises(ToolError, match="422: Invalid input:") as err:
        _call(server, name="x")
    message = str(err.value)
    assert "body.name: too long" in message
    assert "body.due_date: bad date" in message


def test_not_found_response() -> None:
    server = _server(_error(HTTPStatus.NOT_FOUND, "Entity does not exist", "no todo 1"))
    with pytest.raises(ToolError, match="404: Entity does not exist: no todo 1"):
        _call(server)


def test_webapi_auth_failure_is_the_same_kind_of_tool_error() -> None:
    server = _server(_error(HTTPStatus.UNAUTHORIZED, "Expired", "token expired"))
    with pytest.raises(ToolError, match="401: Expired: token expired"):
        _call(server)


def test_server_failure_is_a_tool_error_with_the_status() -> None:
    server = _server(_error(HTTPStatus.INTERNAL_SERVER_ERROR, "Boom", "secret stack"))
    with pytest.raises(ToolError, match="500: Boom: secret stack"):
        _call(server)


def test_unreachable_server() -> None:
    def respond(_body: dict[str, Any]) -> Any:  # type: ignore[explicit-any]
        raise httpx.ConnectError("refused")

    with pytest.raises(ToolError, match="Could not reach the Web API"):
        _call(_server(respond))


def test_missing_token() -> None:
    with pytest.raises(ToolError, match="Not authenticated"):
        _call(_server(lambda _b: _ok(), signed_in=False))


def test_unexpected_exception_stays_a_crash() -> None:
    def respond(_body: dict[str, Any]) -> Any:  # type: ignore[explicit-any]
        raise RuntimeError("bug")

    with pytest.raises(UnexpectedToolError):
        _call(_server(respond))


def test_the_properties_come_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After the service's Config.project, the nearest one up from its code."""
    loaded: list[Path] = []
    monkeypatch.setattr(dotenv, "load_dotenv", _record_loads(loaded))
    for name, value in {
        "HOST": "127.0.0.1",
        "PORT": "8040",
        "SENTRY_DSN": "https://sentry.test/3",
        "SENTRY_TRACES_SAMPLE_RATE": "0.1",
        "WEBAPI_SERVER_HOST": "webapi.test",
        "WEBAPI_SERVER_PORT": "8010",
        "PUBLIC_URL": "https://mcp.test/",
        "WEBUI_URL": "https://app.test",
    }.items():
        monkeypatch.setenv(name, value)

    assert build_mcp_properties() == JupiterMcpProperties(
        host="127.0.0.1",
        port=8040,
        sentry_dsn="https://sentry.test/3",
        sentry_traces_sample_rate=0.1,
        webapi_url="http://webapi.test:8010",
        public_url="https://mcp.test",
        webui_url="https://app.test",
    )
    assert loaded == [Path("src/mcp/Config.project")]


_PROPERTIES = JupiterMcpProperties(
    host="127.0.0.1",
    port=8040,
    sentry_dsn="",
    sentry_traces_sample_rate=0.0,
    webapi_url="http://webapi.test",
    public_url="https://mcp.test",
    webui_url="https://app.test",
)


def _ports(
    answer: Callable[[httpx2.Request], httpx2.Response] | None = None,
) -> JupiterMcpPorts:
    webapi_client = WebApiClient(make_global_properties(), "http://webapi.test")
    if answer is not None:
        webapi_client.client = Client(
            base_url="http://webapi.test",
            httpx_args={"transport": httpx2.MockTransport(answer)},
        )
    return JupiterMcpPorts(webapi_client=webapi_client)


def _jupiter_service(
    answer: Callable[[httpx2.Request], httpx2.Response] | None = None,
) -> JupiterMcpService:
    return JupiterMcpService.build(
        _ports(answer), make_global_properties(), _PROPERTIES
    )


def test_the_service_describes_itself_from_the_config() -> None:
    service = _jupiter_service()
    global_properties = make_global_properties()

    assert service.description == global_properties.description
    assert service.version == str(global_properties.version)
    assert (service.host, service.port) == ("127.0.0.1", 8040)
    assert service.public_url == "https://mcp.test"
    assert service.consent_url == "https://app.test/app/oauth/authorize"


def test_resources_and_tools_call_the_webapi_as_the_caller_from_the_mcp() -> None:
    """With the caller's token, the MCP's front door and the request's trace."""
    ports = _ports()
    global_properties = make_global_properties()
    resource = JupiterMcpResource.resource(
        "jupiter://working-mem", working_mem_load_current
    )(ports, global_properties, _PROPERTIES)
    tool = JupiterMcpTool.tool("load-todo", "Load a todo", todo_task_load)(
        ports, global_properties, _PROPERTIES
    )
    trace_id = TraceId.new()

    for item in (resource, tool):
        client = item.get_authenticated_client(ports, trace_id, "the-token")
        assert client.token == "the-token"  # nosec B105 - not a real secret
        assert client._base_url == "http://webapi.test"
        assert client._headers[FRONTDOOR_HEADER].endswith(":mcp:mcp:mcp")
        assert client._headers[TRACE_ID_HEADER] == trace_id.the_trace_id


async def test_an_mcp_key_is_exchanged_for_a_token() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/mcp-key-exchange"
        return httpx2.Response(
            200,
            json={"auth_token_ext": "a-token"},  # nosec B105 - not a real secret
        )  # nosec B105 - not a real secret

    assert await _jupiter_service(_answer)._do_key_exchange("k") == "a-token"


async def test_a_key_the_webapi_refuses_gives_no_token() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(401, json={"reason": "No key", "detail": "No key"})

    assert await _jupiter_service(_answer)._do_key_exchange("k") is None


_TOKENS = {
    "auth_token_ext": "access",
    "refresh_token": "or_1.s",
    "expires_in_secs": 60,
}  # nosec B105 - not a real secret


async def test_a_code_is_exchanged_for_tokens() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/o-auth-token-exchange"
        return httpx2.Response(200, json=_TOKENS)

    tokens = await _jupiter_service(_answer)._do_code_exchange(
        "code", "verifier", "client", "https://client.test/cb", "https://mcp.test"
    )

    assert tokens == OAuthTokens(
        access_token="access",
        refresh_token="or_1.s",
        expires_in=60,  # nosec B106 - not a real secret
    )


async def test_a_refresh_token_is_exchanged_for_tokens() -> None:
    def _answer(request: httpx2.Request) -> httpx2.Response:
        assert request.url.path == "/o-auth-token-refresh"
        return httpx2.Response(200, json=_TOKENS)

    tokens = await _jupiter_service(_answer)._do_refresh("or_1.s", "client")

    assert tokens.access_token == "access"  # nosec B105 - not a real secret


@pytest.mark.parametrize(
    ("status", "body", "error", "description"),
    [
        (
            400,
            {"reason": "invalid_grant", "detail": "The code was used"},
            "invalid_grant",
            "The code was used",
        ),
        (
            422,
            {
                "reason": "Bad input",
                "detail": [{"loc": ["code"], "msg": "Missing", "type": "missing"}],
            },
            "invalid_request",
            "Invalid request",
        ),
        (502, {"reason": "Down", "detail": "Down"}, "server_error", None),
    ],
)
async def test_a_failed_exchange_is_the_oauth_error_it_carries(  # type: ignore[explicit-any]
    status: int, body: dict[str, Any], error: str, description: str | None
) -> None:
    """The web API's own OAuth errors pass on; anything else is a bad request or a failure."""

    def _answer(request: httpx2.Request) -> httpx2.Response:
        return httpx2.Response(status, json=body)

    with pytest.raises(OAuthTokenError) as raised:
        await _jupiter_service(_answer)._do_refresh("or_1.s", "client")

    assert raised.value.error == error
    if description is not None:
        assert raised.value.description == description

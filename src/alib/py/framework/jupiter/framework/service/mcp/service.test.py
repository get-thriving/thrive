"""Tests for the OAuth endpoints and bearer authentication of the MCP service."""

import asyncio
import base64
import json
import time
from contextvars import ContextVar
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest
import uvicorn
from jupiter.framework.service.mcp.oauth_token_error import OAuthTokenError
from jupiter.framework.service.mcp.oauth_tokens import OAuthTokens
from jupiter.framework.service.mcp.service import (
    McpItem,
    McpService,
    _McpKeyPathMiddleware,
)
from starlette.testclient import TestClient

_PUBLIC = "https://mcp.example.com"
_CONSENT = "https://app.example.com/consent"
_RESOURCE = f"{_PUBLIC}/mcp"
_PKCE = {
    "response_type": "code",
    "client_id": "https://claude.ai/client.json",
    "redirect_uri": "http://127.0.0.1:53682/callback",
    "code_challenge": "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM",
    "code_challenge_method": "S256",
    "state": "xyz",
}


def _jwt(exp_in_secs: int) -> str:
    def b64(data: dict[str, Any]) -> str:  # type: ignore[explicit-any]
        raw = base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=")
        return raw.decode()

    return f"{b64({'alg': 'HS256'})}.{b64({'exp': time.time() + exp_in_secs})}.sig"


class _FakeService(McpService[Any, Any, Any]):  # type: ignore[explicit-any]
    description = "test"  # type: ignore[assignment]
    version = "0"  # type: ignore[assignment]
    host = "localhost"  # type: ignore[assignment]
    port = 0  # type: ignore[assignment]
    public_url = _PUBLIC  # type: ignore[assignment]
    consent_url = _CONSENT  # type: ignore[assignment]

    calls: list[tuple[Any, ...]]  # type: ignore[explicit-any]

    async def _do_key_exchange(self, key_str: str) -> str | None:
        return None

    async def _do_code_exchange(
        self,
        code: str,
        code_verifier: str,
        client_id: str,
        redirect_uri: str,
        resource: str,
    ) -> OAuthTokens:
        self.calls.append((code, code_verifier, client_id, redirect_uri, resource))
        if code == "bad-code":
            raise OAuthTokenError("invalid_grant", "Code does not match")
        return OAuthTokens("access-1", "refresh-1", 3600)

    async def _do_refresh(self, refresh_token: str, client_id: str) -> OAuthTokens:
        self.calls.append((refresh_token, client_id))
        return OAuthTokens("access-2", "refresh-2", 3600)


def _client() -> TestClient:
    service = _FakeService.build(object(), SimpleNamespace(), SimpleNamespace())
    service.calls = []
    client = TestClient(service._fast_app, follow_redirects=False)
    client.calls = service.calls  # type: ignore[attr-defined]
    return client


def test_protected_resource_metadata_names_the_resource_and_the_server() -> None:
    body = _client().get("/.well-known/oauth-protected-resource").json()
    assert body["resource"] == _RESOURCE
    assert body["authorization_servers"] == [_PUBLIC]


def test_authorization_server_metadata_advertises_pkce_and_public_clients() -> None:
    body = _client().get("/.well-known/oauth-authorization-server").json()
    assert body["authorization_endpoint"] == f"{_PUBLIC}/authorize"
    assert body["token_endpoint"] == f"{_PUBLIC}/token"
    assert body["code_challenge_methods_supported"] == ["S256"]
    assert "none" in body["token_endpoint_auth_methods_supported"]
    assert body["client_id_metadata_document_supported"] is True
    assert body["authorization_response_iss_parameter_supported"] is True


def test_authorize_sends_the_browser_to_the_consent_page_with_the_request() -> None:
    response = _client().get("/authorize", params=_PKCE)
    assert response.status_code == 302
    target = urlsplit(response.headers["location"])
    assert f"{target.scheme}://{target.netloc}{target.path}" == _CONSENT
    query = parse_qs(target.query)
    assert query["client_id"] == [_PKCE["client_id"]]
    assert query["state"] == ["xyz"]
    assert query["resource"] == [_RESOURCE]
    assert query["issuer"] == [_PUBLIC]


def test_authorize_names_the_issuer_itself_whatever_the_request_says() -> None:
    response = _client().get(
        "/authorize", params={**_PKCE, "issuer": "https://evil.example.com"}
    )
    assert response.status_code == 302
    query = parse_qs(urlsplit(response.headers["location"]).query)
    assert query["issuer"] == [_PUBLIC]


def test_authorize_rejects_requests_without_s256_pkce() -> None:
    for broken in (
        {**_PKCE, "code_challenge_method": "plain"},
        {k: v for k, v in _PKCE.items() if k != "code_challenge"},
        {**_PKCE, "response_type": "token"},
        {k: v for k, v in _PKCE.items() if k != "redirect_uri"},
        {**_PKCE, "resource": "https://other.example.com/mcp"},
    ):
        assert _client().get("/authorize", params=broken).status_code == 400


def test_token_exchanges_a_code() -> None:
    client = _client()
    response = client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "code": "oc_1.abc",
            "code_verifier": "verifier",
            "client_id": "c",
            "redirect_uri": "http://127.0.0.1:1/callback",
        },
    )
    assert response.status_code == 200
    assert response.json() == {
        "access_token": "access-1",
        "token_type": "Bearer",
        "expires_in": 3600,
        "refresh_token": "refresh-1",
    }
    assert response.headers["cache-control"] == "no-store"
    assert client.calls[0] == (  # type: ignore[attr-defined]
        "oc_1.abc",
        "verifier",
        "c",
        "http://127.0.0.1:1/callback",
        _RESOURCE,
    )


def test_token_refreshes() -> None:
    response = _client().post(
        "/token",
        data={
            "grant_type": "refresh_token",
            "refresh_token": "or_1.x",
            "client_id": "c",
        },
    )
    assert response.json()["refresh_token"] == "refresh-2"


def test_token_reports_oauth_errors() -> None:
    client = _client()
    bad_grant = client.post(
        "/token",
        data={
            "grant_type": "authorization_code",
            "code": "bad-code",
            "code_verifier": "v",
            "client_id": "c",
            "redirect_uri": "http://127.0.0.1:1/callback",
        },
    )
    assert bad_grant.status_code == 400
    assert bad_grant.json()["error"] == "invalid_grant"

    missing = client.post("/token", data={"grant_type": "refresh_token"})
    assert missing.json()["error"] == "invalid_request"

    unsupported = client.post("/token", data={"grant_type": "password"})
    assert unsupported.json()["error"] == "unsupported_grant_type"


async def _drive(
    middleware: _McpKeyPathMiddleware, path: str, headers: list[tuple[bytes, bytes]]
) -> tuple[int, dict[bytes, bytes], str | None]:
    sent: list[dict[str, Any]] = []  # type: ignore[explicit-any]

    async def receive() -> dict[str, Any]:  # type: ignore[explicit-any]
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:  # type: ignore[explicit-any]
        sent.append(message)

    scope = {"type": "http", "path": path, "headers": headers}
    token_var = middleware._auth_token_var
    seen: list[str | None] = []

    async def mcp_app(scope: Any, receive: Any, send: Any) -> None:  # type: ignore[explicit-any]
        seen.append(token_var.get())
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"mcp"})

    middleware._mcp_asgi_app = mcp_app
    await middleware(scope, receive, send)
    start = sent[0]
    return start["status"], dict(start["headers"]), seen[0] if seen else None


def _middleware() -> _McpKeyPathMiddleware:
    async def unused(scope: Any, receive: Any, send: Any) -> None:  # type: ignore[explicit-any]
        raise AssertionError("not expected")

    async def key_exchange(key: str) -> str | None:
        return None

    token_var: ContextVar[str | None] = ContextVar("t", default=None)
    return _McpKeyPathMiddleware(
        mcp_asgi_app=unused,
        fastapi_asgi_app=unused,
        key_exchange_fn=key_exchange,
        auth_token_var=token_var,
        resource_metadata_url=f"{_PUBLIC}/.well-known/oauth-protected-resource",
    )


def test_mcp_without_a_token_gets_the_discovery_challenge() -> None:
    status, headers, _ = asyncio.run(_drive(_middleware(), "/mcp", []))
    assert status == 401
    assert headers[b"www-authenticate"] == (
        b'Bearer resource_metadata="https://mcp.example.com/.well-known/oauth-protected-resource"'
    )


def test_mcp_with_an_expired_token_asks_to_refresh() -> None:
    headers = [(b"authorization", f"Bearer {_jwt(-5)}".encode())]
    status, response_headers, _ = asyncio.run(_drive(_middleware(), "/mcp", headers))
    assert status == 401
    assert b'error="invalid_token"' in response_headers[b"www-authenticate"]


def test_mcp_with_a_live_token_passes_it_through() -> None:
    token = _jwt(300)
    headers = [(b"authorization", f"Bearer {token}".encode())]
    status, _, seen = asyncio.run(_drive(_middleware(), "/mcp", headers))
    assert status == 200
    assert seen == token


def test_mcp_accepts_the_bearer_scheme_in_any_case() -> None:
    token = _jwt(300)
    headers = [(b"authorization", f"bearer {token}".encode())]
    status, _, seen = asyncio.run(_drive(_middleware(), "/mcp", headers))
    assert status == 200
    assert seen == token


def test_mcp_ignores_other_authorization_schemes() -> None:
    headers = [(b"authorization", b"Basic abc")]
    status, response_headers, _ = asyncio.run(_drive(_middleware(), "/mcp", headers))
    assert status == 401
    assert b"error=" not in response_headers[b"www-authenticate"]


def test_mcp_rejects_tokens_that_are_not_jwts_with_an_invalid_token_error() -> None:
    for token in ("not-a-jwt", "a.b.c", ""):
        headers = [(b"authorization", f"Bearer {token}".encode())]
        status, response_headers, _ = asyncio.run(
            _drive(_middleware(), "/mcp", headers)
        )
        assert status == 401
        if token:
            assert b'error="invalid_token"' in response_headers[b"www-authenticate"]


def _asgi_recorder(
    name: str, seen: list[tuple[str, dict[str, Any]]]  # type: ignore[explicit-any]
) -> Any:  # type: ignore[explicit-any]
    """An ASGI app that notes what it is handed and answers with its name."""

    async def app(scope: Any, receive: Any, send: Any) -> None:  # type: ignore[explicit-any]
        seen.append((name, dict(scope)))
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": name.encode()})

    return app


def _keyed_middleware(
    seen: list[tuple[str, dict[str, Any]]],  # type: ignore[explicit-any]
    tokens: list[str | None],
) -> _McpKeyPathMiddleware:
    """A middleware for which the key `good` is a token and any other is none."""

    async def key_exchange(key: str) -> str | None:
        return "token-for-good" if key == "good" else None

    token_var: ContextVar[str | None] = ContextVar("t", default=None)
    mcp_app = _asgi_recorder("mcp", seen)

    async def mcp_noting_the_token(scope: Any, receive: Any, send: Any) -> None:  # type: ignore[explicit-any]
        tokens.append(token_var.get())
        await mcp_app(scope, receive, send)

    return _McpKeyPathMiddleware(
        mcp_asgi_app=mcp_noting_the_token,
        fastapi_asgi_app=_asgi_recorder("fastapi", seen),
        key_exchange_fn=key_exchange,
        auth_token_var=token_var,
        resource_metadata_url=f"{_PUBLIC}/.well-known/oauth-protected-resource",
    )


async def _call(  # type: ignore[explicit-any]
    middleware: _McpKeyPathMiddleware, scope: dict[str, Any]
) -> list[dict[str, Any]]:
    sent: list[dict[str, Any]] = []  # type: ignore[explicit-any]

    async def receive() -> dict[str, Any]:  # type: ignore[explicit-any]
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:  # type: ignore[explicit-any]
        sent.append(message)

    await middleware(scope, receive, send)
    return sent


def test_an_mcp_key_in_the_path_is_exchanged_for_a_token_and_the_path_rewritten() -> (
    None
):
    """The MCP server sees `/mcp` and the token, which is unset after."""
    seen: list[tuple[str, dict[str, Any]]] = []  # type: ignore[explicit-any]
    tokens: list[str | None] = []
    middleware = _keyed_middleware(seen, tokens)

    sent = asyncio.run(
        _call(
            middleware,
            {
                "type": "http",
                "path": "/v1/good/mcp/messages",
                "raw_path": b"/v1/good/mcp/messages",
                "headers": [],
            },
        )
    )

    assert sent[1]["body"] == b"mcp"
    ((name, scope),) = seen
    assert (name, scope["path"], scope["raw_path"]) == (
        "mcp",
        "/mcp/messages",
        b"/mcp/messages",
    )
    assert tokens == ["token-for-good"]
    assert middleware._auth_token_var.get() is None


def test_an_mcp_key_without_a_raw_path_is_rewritten_too() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []  # type: ignore[explicit-any]
    middleware = _keyed_middleware(seen, [])

    asyncio.run(
        _call(middleware, {"type": "http", "path": "/v1/good/mcp", "headers": []})
    )

    ((_, scope),) = seen
    assert scope["path"] == "/mcp"
    assert "raw_path" not in scope


def test_an_unknown_mcp_key_is_unauthorized() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []  # type: ignore[explicit-any]
    middleware = _keyed_middleware(seen, [])

    sent = asyncio.run(
        _call(middleware, {"type": "http", "path": "/v1/bad/mcp", "headers": []})
    )

    assert sent[0]["status"] == 401
    assert sent[1]["body"] == b"Invalid or unknown MCP key"
    assert seen == []


def test_a_websocket_with_an_unknown_mcp_key_is_dropped() -> None:
    """There is no response to send on a websocket that was never accepted."""
    seen: list[tuple[str, dict[str, Any]]] = []  # type: ignore[explicit-any]
    middleware = _keyed_middleware(seen, [])

    sent = asyncio.run(
        _call(middleware, {"type": "websocket", "path": "/v1/bad/mcp", "headers": []})
    )

    assert sent == []
    assert seen == []


def test_every_other_path_goes_to_the_web_app() -> None:
    seen: list[tuple[str, dict[str, Any]]] = []  # type: ignore[explicit-any]
    middleware = _keyed_middleware(seen, [])

    asyncio.run(_call(middleware, {"type": "http", "path": "/healthz", "headers": []}))
    asyncio.run(_call(middleware, {"type": "websocket", "path": "/mcp", "headers": []}))

    assert [(name, scope["path"]) for name, scope in seen] == [
        ("fastapi", "/healthz"),
        ("fastapi", "/mcp"),
    ]


def _lifespan_app(  # type: ignore[explicit-any]
    name: str, events: list[str], fails_at: str | None = None
) -> Any:
    """An app that starts and stops, or fails to, as Starlette's do."""

    async def app(scope: Any, receive: Any, send: Any) -> None:  # type: ignore[explicit-any]
        assert scope["type"] == "lifespan"
        while True:
            message = await receive()
            stage = message["type"].removeprefix("lifespan.")
            if stage == fails_at:
                await send({"type": f"{message['type']}.failed", "message": name})
                raise RuntimeError(f"{name} failed")
            events.append(f"{name} {stage}")
            await send({"type": f"{message['type']}.complete"})
            if stage == "shutdown":
                return

    return app


def _run_lifespan(  # type: ignore[explicit-any]
    mcp_asgi_app: Any, fastapi_asgi_app: Any
) -> list[dict[str, Any]]:
    """What the server is told, over a start and a stop."""

    async def key_exchange(key: str) -> str | None:
        return None

    middleware = _McpKeyPathMiddleware(
        mcp_asgi_app=mcp_asgi_app,
        fastapi_asgi_app=fastapi_asgi_app,
        key_exchange_fn=key_exchange,
        auth_token_var=ContextVar("t", default=None),
        resource_metadata_url="",
    )
    to_server = iter([{"type": "lifespan.startup"}, {"type": "lifespan.shutdown"}])
    to_runner: list[dict[str, Any]] = []  # type: ignore[explicit-any]

    async def receive() -> dict[str, Any]:  # type: ignore[explicit-any]
        return next(to_server)

    async def send(message: dict[str, Any]) -> None:  # type: ignore[explicit-any]
        to_runner.append(message)

    asyncio.run(middleware({"type": "lifespan"}, receive, send))
    return to_runner


def test_the_lifespan_starts_and_stops_both_apps() -> None:
    """The server is told it started only once both have, and the same for stopping."""
    events: list[str] = []

    to_runner = _run_lifespan(
        _lifespan_app("mcp", events), _lifespan_app("fastapi", events)
    )

    assert sorted(events) == [
        "fastapi shutdown",
        "fastapi startup",
        "mcp shutdown",
        "mcp startup",
    ]
    assert to_runner == [
        {"type": "lifespan.startup.complete"},
        {"type": "lifespan.shutdown.complete"},
    ]


def test_an_app_that_fails_to_start_stops_the_other_and_fails_the_start() -> None:
    """The server hears of the failure and exits, rather than waiting for ever."""
    events: list[str] = []

    to_runner = _run_lifespan(
        _lifespan_app("mcp", events, fails_at="startup"),
        _lifespan_app("fastapi", events),
    )

    assert sorted(events) == ["fastapi shutdown", "fastapi startup"]
    assert to_runner == [{"type": "lifespan.startup.failed", "message": "mcp"}]


def test_an_app_that_fails_to_stop_fails_the_stop() -> None:
    """The other still stops."""
    events: list[str] = []

    to_runner = _run_lifespan(
        _lifespan_app("mcp", events),
        _lifespan_app("fastapi", events, fails_at="shutdown"),
    )

    assert sorted(events) == ["fastapi startup", "mcp shutdown", "mcp startup"]
    assert to_runner == [
        {"type": "lifespan.startup.complete"},
        {"type": "lifespan.shutdown.failed", "message": "fastapi"},
    ]


def test_the_service_is_healthy() -> None:
    assert _client().get("/healthz").status_code == 200


async def test_running_serves_the_web_app_and_the_mcp_server_under_cors(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the service's own logging, and the headers MCP clients read exposed."""
    served: list[uvicorn.Config] = []

    async def _serve(server: uvicorn.Server) -> None:
        served.append(server.config)

    monkeypatch.setattr(uvicorn.Server, "serve", _serve)
    service = _FakeService.build(object(), SimpleNamespace(), SimpleNamespace())

    await service.run()

    (config,) = served
    assert (config.host, config.port) == ("localhost", 0)
    assert config.log_config is None
    with TestClient(config.app) as client:  # type: ignore[arg-type]
        assert client.get("/healthz").status_code == 200
        unknown = client.get("/v1/nope/mcp")
        assert unknown.status_code == 401
        challenge = client.post("/mcp", headers={"Origin": "https://claude.ai"})
        assert challenge.headers["www-authenticate"] == (
            f'Bearer resource_metadata="{_PUBLIC}/.well-known/oauth-protected-resource"'
        )
        assert "www-authenticate" in challenge.headers["access-control-expose-headers"]


class _NotedItem(McpItem):
    """An item that notes what it was attached to."""

    attached: list[tuple[object, object, object]] = []  # noqa: RUF012

    def attach(  # type: ignore[explicit-any]
        self, mcp_server: Any, auth_token_var: ContextVar[str | None], ports: Any
    ) -> None:
        _NotedItem.attached.append((mcp_server, auth_token_var, ports))


def test_building_attaches_each_item_to_the_mcp_server() -> None:
    ports = object()
    _NotedItem.attached = []

    service = _FakeService.build(
        ports, SimpleNamespace(), SimpleNamespace(), lambda *_: _NotedItem()
    )

    assert _NotedItem.attached == [
        (service._mcp_server, service._auth_token_var, ports)
    ]

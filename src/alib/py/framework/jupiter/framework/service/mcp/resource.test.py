"""Tests for the MCP resources that proxy read-only calls to the web API."""

import json
import typing
from contextvars import ContextVar
from http import HTTPStatus
from typing import Any, Optional, Union

import attr
import httpx
import pytest
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.service.mcp.resource import (
    McpApiGatewayResource,
    _to_primitive_type,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from jupiter.framework.testing.sample_web_api_client import (
    Dimensions,
    ErrorResponse,
    FindBooksArgs,
    FindBooksResult,
    Genre,
    Response,
    SampleClient,
    ScriptedApi,
    ShelfCounts,
    Unset,
    count_books,
    find_books,
)
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError
from mcp.types import InputRequiredResult


class _Resource(
    McpApiGatewayResource[  # type: ignore[explicit-any]
        SamplePorts,
        SampleGlobalProperties,
        SampleServiceProperties,
        SampleClient,
        Unset,
        ErrorResponse,
        Any,
        Any,
        Any,
    ]
):
    """A resource whose client calls the scripted API it is attached with."""

    def get_authenticated_client(  # type: ignore[explicit-any]
        self, ports: Any, trace_id: TraceId, token: str
    ) -> SampleClient:
        assert isinstance(ports, ScriptedApi)
        return ports.client(token)


_BOOKS = _Resource.resource("sample://shelves/{ref_id}/books/{genre}", find_books)
_COUNTS = _Resource.resource("sample://shelf-counts", count_books)


def _server(api: ScriptedApi, token: str | None, *resources: Any) -> MCPServer:  # type: ignore[explicit-any]
    server = MCPServer("test")
    token_var: ContextVar[str | None] = ContextVar("token", default=token)
    for build in resources:
        build(
            SamplePorts(), SampleGlobalProperties(), SampleServiceProperties()
        ).attach(server, token_var, api)
    return server


async def _read(server: MCPServer, uri: str) -> object:
    read = await server.read_resource(uri)
    assert not isinstance(read, InputRequiredResult)
    (contents,) = list(read)
    assert isinstance(contents, ReadResourceContents)
    assert isinstance(contents.content, str)
    return json.loads(contents.content)


@pytest.mark.parametrize(
    ("tp", "primitive"),
    [
        (type(None), type(None)),
        (str, str),
        (int, int),
        (float, float),
        (bool, bool),
        (Genre, str),
        (Dimensions, str),
        (bytes, str),
        (int | None, Optional[int]),
        (Optional[Genre], Optional[str]),
        (Union[None], type(None)),
        (int | str, Union[int, str]),
        (int | Genre | None, Optional[Union[int, str]]),
        (list[Genre], list[str]),
        (list, str),
    ],
)
def test_types_are_made_primitive_for_the_mcp_schema(  # type: ignore[explicit-any]
    tp: Any, primitive: Any
) -> None:
    """Enums and classes become strings, unions and lists keep their shape."""
    assert _to_primitive_type(tp) == primitive


async def test_a_resource_is_a_template_of_its_uri() -> None:
    """Its parameters are the fields named in the URI, made primitive."""
    server = _server(ScriptedApi(), "token-1", _BOOKS, _COUNTS)

    (template,) = await server.list_resource_templates()
    (plain,) = await server.list_resources()

    assert template.uri_template == "sample://shelves/{ref_id}/books/{genre}"
    assert template.name == "shelves_{ref_id}_books_{genre}"
    assert str(plain.uri) == "sample://shelf-counts"
    assert plain.name == "shelf_counts"


async def test_a_resource_reads_through_the_api() -> None:
    """With the arguments from its URI, and answers with the result as JSON."""
    api = ScriptedApi(
        answers={
            "find_books": Response(
                status_code=HTTPStatus.OK,
                parsed=FindBooksResult(books=[], counts=ShelfCounts({"7": 0})),
            )
        }
    )
    server = _server(api, "token-1", _BOOKS)

    answer = await _read(server, "sample://shelves/7/books/history")

    assert answer == {"books": [], "counts": {"7": 0}}
    ((name, body, token),) = api.calls
    assert (name, token) == ("find_books", "token-1")
    assert body == FindBooksArgs(ref_id="7", genre=Genre.HISTORY)


async def test_a_resource_with_no_arguments_sends_the_unset_marker() -> None:
    """And an answer with no `to_dict` is sent as its text."""
    api = ScriptedApi(answers={"count": Response(status_code=HTTPStatus.OK, parsed=3)})
    server = _server(api, "token-1", _COUNTS)

    assert await _read(server, "sample://shelf-counts") == "3"
    assert isinstance(api.calls[0][1], Unset)


async def test_a_resource_needs_a_token() -> None:
    """With none, it fails as a resource does, and calls nothing."""
    api = ScriptedApi()
    server = _server(api, None, _COUNTS)

    with pytest.raises(ResourceError, match="Not authenticated"):
        await _read(server, "sample://shelf-counts")
    assert api.calls == []


async def test_a_resource_whose_call_fails_says_what_the_api_said() -> None:
    """Its status, reason and detail, as a tool does."""
    api = ScriptedApi(
        answers={
            "count": Response(
                status_code=HTTPStatus.FORBIDDEN,
                parsed=ErrorResponse("no-access", "Not yours"),
            )
        }
    )
    server = _server(api, "token-1", _COUNTS)

    with pytest.raises(ResourceError, match="403: no-access: Not yours"):
        await _read(server, "sample://shelf-counts")


async def test_a_resource_with_arguments_that_make_no_sense_fails() -> None:
    """And says why."""
    server = _server(ScriptedApi(), "token-1", _BOOKS)

    with pytest.raises(ResourceError, match="Invalid arguments"):
        await _read(server, "sample://shelves/7/books/poetry")


async def test_a_resource_that_cannot_reach_the_api_says_so() -> None:
    """A transport error is a failure to try again later."""
    api = ScriptedApi(answers={"count": httpx.ConnectError("down")})
    server = _server(api, "token-1", _COUNTS)

    with pytest.raises(ResourceError, match="Could not reach the Web API"):
        await _read(server, "sample://shelf-counts")


def test_a_resource_knows_its_unset_marker_and_error_response() -> None:
    """From how it parameterises the base class, or not at all."""
    assert _Resource.unset_marker_type() is Unset
    assert isinstance(_Resource.unset_marker(), Unset)
    assert _Resource.error_response_type() is ErrorResponse
    with pytest.raises(TypeError, match="_WebApiUnsetMarkerT"):
        McpApiGatewayResource.unset_marker_type()
    with pytest.raises(TypeError, match="_WebApiClientErrorResponseT"):
        McpApiGatewayResource.error_response_type()


@attr.s
class _Untyped:
    """Arguments with a field that says no type."""

    ref_id = attr.ib()  # type: ignore[var-annotated]

    @classmethod
    def from_dict(cls, src: dict[str, object]) -> "_Untyped":
        return cls(ref_id=src["ref_id"])


async def _untyped_call(  # type: ignore[explicit-any]
    *, client: SampleClient, body: _Untyped | Unset
) -> Response[ErrorResponse | Any]:
    raise AssertionError("not called")


async def test_a_field_with_no_type_is_taken_as_a_string() -> None:
    server = _server(
        ScriptedApi(),
        "token-1",
        _Resource.resource("sample://untyped/{ref_id}", _untyped_call),
    )

    (template,) = await server.list_resource_templates()

    assert template.uri_template == "sample://untyped/{ref_id}"


def test_a_bare_list_stays_a_list() -> None:
    """As an untyped `typing.List` says nothing of what it holds."""
    assert _to_primitive_type(typing.List) is list  # noqa: UP006

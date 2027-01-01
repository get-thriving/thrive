"""Tests for the MCP tools that proxy calls to the web API."""

import json
from contextvars import ContextVar
from http import HTTPStatus
from typing import Any, cast

import attr
import httpx
import pytest
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.service.mcp.tool import (
    McpApiGatewayTool,
    _NotProvided,
    _update_action_value_hint,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from jupiter.framework.testing.sample_web_api_client import (
    BookCard,
    BookIsbnUpdate,
    BookNameUpdate,
    Dimensions,
    ErrorResponse,
    FindBooksArgs,
    Genre,
    RenameBookArgs,
    Response,
    SampleClient,
    ScriptedApi,
    Unset,
    count_books,
    find_books,
    rename_book,
)
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, TextContent

_DUNE = BookCard(
    ref_id="1",
    name="Dune",
    genre=Genre.FICTION,
    dimensions=Dimensions(width_mm=108, height_mm=174),
)


class _Tool(
    McpApiGatewayTool[  # type: ignore[explicit-any]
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
    """A tool whose client calls the scripted API it is attached with."""

    def get_authenticated_client(  # type: ignore[explicit-any]
        self, ports: Any, trace_id: TraceId, token: str
    ) -> SampleClient:
        assert isinstance(ports, ScriptedApi)
        return ports.client(token)


def _server(api: ScriptedApi, token: str | None, *tools: Any) -> MCPServer:  # type: ignore[explicit-any]
    server = MCPServer("test")
    token_var: ContextVar[str | None] = ContextVar("token", default=token)
    for build in tools:
        build(
            SamplePorts(), SampleGlobalProperties(), SampleServiceProperties()
        ).attach(server, token_var, api)
    return server


async def _call(server: MCPServer, tool: str, arguments: dict[str, object]) -> object:
    result = await server.call_tool(tool, arguments)
    assert isinstance(result, CallToolResult)
    (text,) = result.content
    assert isinstance(text, TextContent)
    return json.loads(text.text)


def _ok(parsed: object) -> Response[object]:
    return Response(status_code=HTTPStatus.OK, parsed=parsed)


_RENAME = _Tool.tool("rename-book", "Rename a book.", rename_book)
_FIND = _Tool.tool("find-books", "Find books.", find_books)
_COUNT = _Tool.tool("count-books", "Count books.", count_books)


def test_an_update_action_is_known_by_its_two_fields() -> None:
    """`should_change` and `value`, and its value's type is what it wraps."""
    assert _update_action_value_hint(BookNameUpdate, Unset) == str | Unset
    assert _update_action_value_hint(BookIsbnUpdate, Unset) == str | None | Unset
    assert _update_action_value_hint(RenameBookArgs, Unset) is None
    assert _update_action_value_hint(str, Unset) is None


def test_the_sentinel_for_what_was_left_out_names_itself() -> None:
    """In the tool's schema and in errors."""
    assert repr(_NotProvided()) == "NOT_PROVIDED"


async def test_a_tool_takes_the_fields_of_its_arguments() -> None:
    """Required unless they may be unset, and an update action as its value."""
    server = _server(ScriptedApi(), "token-1", _RENAME)

    (tool,) = await server.list_tools()

    assert tool.name == "rename-book"
    assert tool.description == "Rename a book."
    schema = tool.input_schema
    assert set(schema["properties"]) == {"ref_id", "name", "isbn", "genre", "note"}
    assert set(schema["required"]) == {"ref_id", "note"}
    assert "Omit to leave unchanged." in schema["properties"]["name"]["description"]
    assert "Pass null to clear." in schema["properties"]["isbn"]["description"]


async def test_a_tool_calls_the_api_with_its_arguments() -> None:
    """Update actions that were left out do not change, and the answer is JSON."""
    api = ScriptedApi(answers={"rename_book": _ok(_DUNE)})
    server = _server(api, "token-1", _RENAME)

    answer = await _call(
        server,
        "rename-book",
        {"ref_id": "1", "name": "Dune", "isbn": None, "note": None},
    )

    assert answer == _DUNE.to_dict()
    ((name, body, token),) = api.calls
    assert (name, token) == ("rename_book", "token-1")
    assert body == RenameBookArgs(
        ref_id="1",
        name=BookNameUpdate(should_change=True, value="Dune"),
        isbn=BookIsbnUpdate(should_change=True, value=None),
    )


async def test_an_update_action_left_out_does_not_change() -> None:
    """It is sent as not to be changed."""
    api = ScriptedApi(answers={"rename_book": _ok(_DUNE)})
    server = _server(api, "token-1", _RENAME)

    await _call(server, "rename-book", {"ref_id": "1", "note": "kept"})

    assert api.calls[0][1] == RenameBookArgs(
        ref_id="1",
        name=BookNameUpdate(should_change=False),
        isbn=BookIsbnUpdate(should_change=False),
        note="kept",
    )


async def test_a_tool_with_no_arguments_sends_the_unset_marker() -> None:
    """And an answer with no `to_dict` is sent as its text."""
    api = ScriptedApi(answers={"count": _ok(3)})
    server = _server(api, "token-1", _COUNT)

    answer = await _call(server, "count-books", {})

    assert answer == "3"
    assert isinstance(api.calls[0][1], Unset)


async def test_a_tool_needs_a_token() -> None:
    """With none, it refuses before calling anything."""
    api = ScriptedApi()
    server = _server(api, None, _FIND)

    with pytest.raises(ToolError, match="Not authenticated"):
        await server.call_tool("find-books", {"ref_id": "7", "genre": "fiction"})
    assert api.calls == []


async def test_a_tool_with_arguments_that_make_no_sense_fails() -> None:
    """And says why."""
    server = _server(ScriptedApi(), "token-1", _FIND)

    with pytest.raises(ToolError, match="Invalid arguments"):
        await server.call_tool("find-books", {"ref_id": "7", "genre": "poetry"})


async def test_a_tool_whose_call_fails_says_what_the_api_said() -> None:
    """Its status, reason and detail."""
    api = ScriptedApi(
        answers={
            "find_books": Response(
                status_code=HTTPStatus.NOT_FOUND,
                parsed=ErrorResponse("no-shelf", "No shelf 7"),
            )
        }
    )
    server = _server(api, "token-1", _FIND)

    with pytest.raises(ToolError, match="404: no-shelf: No shelf 7"):
        await server.call_tool("find-books", {"ref_id": "7", "genre": "fiction"})


async def test_a_tool_that_cannot_reach_the_api_says_so() -> None:
    """A transport error is a failure to try again later."""
    api = ScriptedApi(answers={"find_books": httpx.ConnectError("down")})
    server = _server(api, "token-1", _FIND)

    with pytest.raises(ToolError, match="Could not reach the Web API"):
        await server.call_tool("find-books", {"ref_id": "7", "genre": "fiction"})


def test_a_tool_knows_its_unset_marker_and_error_response() -> None:
    """From how it parameterises the base class, or not at all."""
    assert _Tool.unset_marker_type() is Unset
    assert isinstance(_Tool.unset_marker(), Unset)
    assert _Tool.error_response_type() is ErrorResponse
    with pytest.raises(TypeError, match="_WebApiUnsetMarkerT"):
        McpApiGatewayTool.unset_marker_type()
    with pytest.raises(TypeError, match="_WebApiClientErrorResponseT"):
        McpApiGatewayTool.error_response_type()


def test_a_built_tool_has_the_calls_types() -> None:
    """Whatever the ports."""
    tool = _FIND(SamplePorts(), SampleGlobalProperties(), SampleServiceProperties())

    assert tool._args is FindBooksArgs
    assert tool._name == "find-books"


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


@attr.define
class _ShelveArgs:
    """Arguments with an object, and with a change to one."""

    size: Dimensions
    box: "_BoxUpdate"

    @classmethod
    def from_dict(cls, src: dict[str, Any]) -> "_ShelveArgs":  # type: ignore[explicit-any]
        return cls(size=Dimensions(**src["size"]), box=_BoxUpdate(**src["box"]))


@attr.define
class _BoxUpdate:
    should_change: bool
    value: Dimensions | Unset = attr.field(factory=Unset)


async def _shelve(
    *, client: SampleClient, body: _ShelveArgs | Unset
) -> Response[ErrorResponse | BookCard]:
    return cast(
        Response[ErrorResponse | BookCard], await client.backend("shelve", body)
    )


async def test_a_tool_takes_objects_as_what_they_are_made_of() -> None:
    """And not as text, which the call could not use."""
    api = ScriptedApi(answers={"shelve": _ok(_DUNE)})
    server = _server(api, "token-1", _Tool.tool("shelve", "Shelve.", _shelve))

    (tool,) = await server.list_tools()
    await _call(
        server,
        "shelve",
        {
            "size": {"width_mm": 1, "height_mm": 2},
            "box": {"width_mm": 3, "height_mm": 4},
        },
    )

    assert set(tool.input_schema["$defs"]["Dimensions"]["required"]) == {
        "width_mm",
        "height_mm",
    }
    ((_, body, _),) = api.calls
    assert isinstance(body, _ShelveArgs)
    assert body.size == Dimensions(width_mm=1, height_mm=2)
    assert body.box.should_change
    with pytest.raises(ToolError, match="height_mm"):
        await server.call_tool("shelve", {"size": {"width_mm": 1}})


async def test_a_field_with_no_type_is_taken_as_a_string() -> None:
    server = _server(
        ScriptedApi(), "token-1", _Tool.tool("untyped", "Untyped.", _untyped_call)
    )

    (tool,) = await server.list_tools()

    assert tool.input_schema["properties"]["ref_id"]["type"] == "string"

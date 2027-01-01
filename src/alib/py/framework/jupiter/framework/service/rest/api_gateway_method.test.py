"""Tests for the API gateway methods, against an imitation of a generated client."""

import sys
import types
from collections.abc import Awaitable, Callable, Iterator
from dataclasses import dataclass, field
from http import HTTPStatus
from typing import Any

import attr
import httpx
import pytest
from fastapi import FastAPI, Request, Response
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.openapi import OPENAPI_ERROR_RESPONSES
from jupiter.framework.ports import Ports
from jupiter.framework.service.rest.api_gateway_method import (
    RestApiGatewayMethod,
    _attrs_type_has_payload,
    _build_openapi_schemas_for_type,
    _build_query_parameters,
    _decompose_union,
    _extract_operation_id_from_api_call,
    _extract_path_parameters,
    _extract_types_from_api_call,
    _resolve_attrs_hints,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.testing.sample_web_api_client import (
    BookCard,
    Dimensions,
    ErrorResponse,
    FindBooksArgs,
    FindBooksResult,
    Genre,
    RemoveBookArgs,
    SampleClient,
    ShelfCounts,
    Unset,
    count_books,
    find_books,
    remove_book,
)
from jupiter.framework.testing.sample_web_api_client import Response as ApiResponse
from starlette.testclient import TestClient

_PATH = "/shelves/{shelves___ref_id}/books"
_TOKEN = "token-1"  # nosec B105 - what the fake key exchange hands out
_DUNE = BookCard(
    ref_id="1",
    name="Dune",
    genre=Genre.FICTION,
    dimensions=Dimensions(width_mm=108, height_mm=174),
)

Answer = ApiResponse[object] | Exception


@dataclass(frozen=True)
class _GatewayPorts(Ports):
    """The API keys the gateway knows, and what the API answers."""

    keys: dict[str, str | Response | Exception] = field(default_factory=dict)
    answers: dict[str, Answer] = field(default_factory=dict)
    calls: list[tuple[str, object, str]] = field(default_factory=list)


class _Gateway(
    RestApiGatewayMethod[  # type: ignore[explicit-any]
        _GatewayPorts,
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
    """A gateway whose keys and API are the ports'."""

    def get_authenticated_client(self, trace_id: TraceId, token: str) -> SampleClient:
        ports = self._ports

        async def backend(name: str, body: object) -> ApiResponse[object]:
            ports.calls.append((name, body, token))
            answer = ports.answers[name]
            if isinstance(answer, Exception):
                raise answer
            return answer

        return SampleClient(token=token, backend=backend)

    async def _do_key_exchange(self, key: str) -> str | Response:
        exchanged = self._ports.keys.get(key, Response(status_code=401))
        if isinstance(exchanged, Exception):
            raise exchanged
        return exchanged


def _ok(parsed: object) -> ApiResponse[object]:
    return ApiResponse(status_code=HTTPStatus.OK, parsed=parsed)


_Builder = Callable[
    [_GatewayPorts, SampleGlobalProperties, SampleServiceProperties],
    RestApiGatewayMethod[Any, Any, Any, Any, Any, Any, Any, Any, Any],  # type: ignore[explicit-any]
]


def _attached(
    builder: _Builder, ports: _GatewayPorts, path: str = _PATH
) -> tuple[RestApiGatewayMethod[Any, Any, Any, Any, Any, Any, Any, Any, Any], FastAPI]:  # type: ignore[explicit-any]
    app = FastAPI()

    @app.middleware("http")
    async def trace(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.trace_id = TraceId.new()
        return await call_next(request)

    method = builder(ports, SampleGlobalProperties(), SampleServiceProperties())
    method.attach_route(app, ["shelves"], path)
    return method, app


@pytest.fixture()
def ports() -> _GatewayPorts:
    """A gateway that knows the key `key-1`."""
    return _GatewayPorts(keys={"key-1": _TOKEN})


@pytest.fixture()
def finder(ports: _GatewayPorts) -> Iterator[TestClient]:
    """A client of the GET that finds books."""
    _, app = _attached(_Gateway.get(find_books), ports)
    with TestClient(app) as client:
        yield client


@pytest.fixture()
def poster(ports: _GatewayPorts) -> Iterator[TestClient]:
    """A client of the same call as a POST."""
    _, app = _attached(_Gateway.post(find_books), ports)
    with TestClient(app) as client:
        yield client


_AUTH = {"Authorization": "Bearer key-1"}


# The helpers.


def test_the_types_come_from_the_call() -> None:
    """The arguments from the body, the result from the response."""
    assert _extract_types_from_api_call(find_books, Unset, ErrorResponse) == (
        FindBooksArgs,
        FindBooksResult,
    )
    assert _extract_types_from_api_call(remove_book, Unset, ErrorResponse) == (
        RemoveBookArgs,
        None,
    )
    assert _extract_types_from_api_call(count_books, Unset, ErrorResponse) == (
        None,
        ShelfCounts,
    )


def test_a_call_with_no_hints_has_no_types() -> None:
    """Nothing to take."""

    async def bare(**kwargs: object) -> None:
        return None

    assert _extract_types_from_api_call(bare, Unset, ErrorResponse) == (None, None)


def test_the_types_are_found_wherever_they_are_in_the_hints() -> None:
    """The body's unset marker may come first; a result may be no union."""

    async def unset_first(body: Unset | FindBooksArgs) -> ApiResponse[ShelfCounts]:
        raise NotImplementedError

    async def only_errors(  # type: ignore[empty-body]
        body: FindBooksArgs,
    ) -> ApiResponse[ErrorResponse]: ...

    async def no_return(body: FindBooksArgs):  # type: ignore[no-untyped-def]
        raise NotImplementedError

    assert _extract_types_from_api_call(unset_first, Unset, ErrorResponse) == (
        FindBooksArgs,
        None,
    )
    assert _extract_types_from_api_call(only_errors, Unset, ErrorResponse) == (
        None,
        None,
    )
    assert _extract_types_from_api_call(no_return, Unset, ErrorResponse) == (
        None,
        None,
    )


def test_the_operation_is_named_for_the_calls_module_and_file() -> None:
    """Or an unknown file, for what has none."""
    assert _extract_operation_id_from_api_call(find_books) == (
        "jupiter.framework.testing.sample_web_api_client.sample_web_api_client"
    )
    assert _extract_operation_id_from_api_call(len) == "builtins.<unknown_file>"


def test_a_payload_is_more_than_an_id() -> None:
    """Only attrs classes with fields beyond `ref_id` have one."""
    assert _attrs_type_has_payload(FindBooksArgs)
    assert not _attrs_type_has_payload(RemoveBookArgs)
    assert not _attrs_type_has_payload(None)
    assert not _attrs_type_has_payload(dict)


def test_path_parameters_are_the_braced_segments() -> None:
    """Each a required string."""
    assert _extract_path_parameters("/a/{x}/b/{y___z}") == [
        {"name": "x", "in": "path", "required": True, "schema": {"type": "string"}},
        {
            "name": "y___z",
            "in": "path",
            "required": True,
            "schema": {"type": "string"},
        },
    ]
    assert _extract_path_parameters("/a") == []


def test_a_union_is_taken_apart() -> None:
    """Into whether it was unset, whether it was none, and the rest."""
    assert _decompose_union(int, Unset) == (False, False, int)
    assert _decompose_union(int | Unset, Unset) == (True, False, int)
    assert _decompose_union(int | None, Unset) == (False, True, int)
    assert _decompose_union(None | Unset, Unset) == (True, True, type(None))
    has_unset, has_none, rest = _decompose_union(int | str | Unset, Unset)
    assert (has_unset, has_none) == (True, False)
    assert set(rest.__args__) == {int, str}


def test_query_parameters_are_the_fields_of_the_arguments() -> None:
    """With their types, and required unless they may be unset."""
    parameters = {
        p["name"]: (p["required"], p["schema"])
        for p in _build_query_parameters(FindBooksArgs, Unset)
    }

    assert "ref_id" not in parameters
    assert "additional_properties" not in parameters
    assert parameters["genre"] == (
        True,
        {"type": "string", "enum": ["fiction", "history"]},
    )
    assert parameters["limit"] == (False, {"type": "integer"})
    assert parameters["title"] == (
        False,
        {"anyOf": [{"type": "string"}, {"type": "null"}]},
    )
    assert parameters["archived"] == (False, {"type": "boolean"})
    assert parameters["min_rating"] == (False, {"type": "number"})
    assert parameters["keywords"] == (
        False,
        {"type": "array", "items": {"type": "string"}},
    )
    assert parameters["any_genre"][1]["items"]["enum"] == ["fiction", "history"]
    assert parameters["pages_or_name"] == (
        False,
        {"anyOf": [{"type": "integer"}, {"type": "string"}]},
    )
    assert parameters["nothing"] == (
        False,
        {"anyOf": [{"type": "null"}, {"type": "null"}]},
    )
    assert parameters["whatever"] == (False, {"type": "string"})
    assert _build_query_parameters(None, Unset) == []
    assert _build_query_parameters(dict, Unset) == []


def test_schemas_are_built_for_a_type_and_all_it_uses() -> None:
    """Classes, enums, lists, dicts and maps, each once."""
    schemas = _build_openapi_schemas_for_type(FindBooksResult, Unset)

    assert set(schemas) == {
        "FindBooksResult",
        "BookCard",
        "Genre",
        "Dimensions",
        "ShelfCounts",
    }
    assert schemas["FindBooksResult"]["required"] == ["books", "counts"]
    assert schemas["FindBooksResult"]["properties"]["books"] == {
        "type": "array",
        "items": {"$ref": "#/components/schemas/BookCard"},
    }
    assert schemas["FindBooksResult"]["properties"]["by_genre"] == {
        "type": "object",
        "additionalProperties": {
            "type": "array",
            "items": {"$ref": "#/components/schemas/BookCard"},
        },
    }
    assert schemas["Genre"] == {
        "title": "Genre",
        "type": "string",
        "enum": ["fiction", "history"],
    }
    assert schemas["ShelfCounts"] == {
        "title": "ShelfCounts",
        "type": "object",
        "additionalProperties": {"type": "integer"},
    }
    assert schemas["BookCard"]["properties"]["sequel"] == {
        "anyOf": [{"$ref": "#/components/schemas/BookCard"}, {"type": "null"}]
    }
    assert schemas["BookCard"]["additionalProperties"] is False
    assert _build_openapi_schemas_for_type(None, Unset) == {}
    assert _build_openapi_schemas_for_type(dict, Unset) == {}


def test_the_id_of_the_arguments_can_be_left_out() -> None:
    """It is in the path, not the body."""
    with_id = _build_openapi_schemas_for_type(FindBooksArgs, Unset)
    without = _build_openapi_schemas_for_type(FindBooksArgs, Unset, exclude_ref_id=True)

    assert "ref_id" in with_id["FindBooksArgs"]["properties"]
    assert "ref_id" not in without["FindBooksArgs"]["properties"]
    assert without["Opaque"] == {"title": "Opaque", "type": "object"}


# The types of a gateway.


def test_a_gateway_knows_its_unset_marker_and_error_response() -> None:
    """From how it parameterises the base class."""
    assert _Gateway.unset_marker_type() is Unset
    assert isinstance(_Gateway.unset_marker(), Unset)
    assert _Gateway.error_response_type() is ErrorResponse


def test_a_gateway_that_does_not_say_its_types_is_refused() -> None:
    """There is nothing to find them from."""
    with pytest.raises(TypeError, match="_WebApiUnsetMarkerT"):
        RestApiGatewayMethod.unset_marker_type()
    with pytest.raises(TypeError, match="_WebApiClientErrorResponseT"):
        RestApiGatewayMethod.error_response_type()


@pytest.mark.parametrize(
    ("build", "verb"),
    [
        (_Gateway.get, "GET"),
        (_Gateway.post, "POST"),
        (_Gateway.put, "PUT"),
        (_Gateway.delete, "DELETE"),
    ],
)
def test_each_verb_builds_a_method_of_it(  # type: ignore[explicit-any]
    build: Callable[[Any], _Builder], verb: str, ports: _GatewayPorts
) -> None:
    """With the call's types."""
    method = build(find_books)(
        ports, SampleGlobalProperties(), SampleServiceProperties()
    )

    assert method.method_name == verb
    assert method._args is FindBooksArgs
    assert method._result is FindBooksResult


# Calling through a gateway.


@pytest.mark.parametrize("authorization", [None, "Basic a2V5LTE=", "Bearer ", "bearer"])
def test_a_call_needs_a_bearer_key(
    finder: TestClient, authorization: str | None
) -> None:
    """Anything else is unauthorised."""
    headers = {} if authorization is None else {"Authorization": authorization}

    response = finder.get("/shelves/7/books?genre=fiction", headers=headers)

    assert response.status_code == 401
    assert response.text == "Missing or invalid Authorization header"


def test_a_key_that_cannot_be_exchanged_is_answered_as_the_exchange_said(
    finder: TestClient,
) -> None:
    """The gateway passes the exchange's answer on."""
    response = finder.get(
        "/shelves/7/books?genre=fiction",
        headers={"Authorization": "Bearer unknown"},
    )

    assert response.status_code == 401


def test_a_slow_exchange_is_a_gateway_timeout(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """Rather than an error of the gateway."""
    ports.keys["slow"] = httpx.ReadTimeout("slow")

    response = finder.get(
        "/shelves/7/books?genre=fiction", headers={"Authorization": "Bearer slow"}
    )

    assert response.status_code == 504


def test_a_get_takes_its_arguments_from_the_query_and_the_path(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """And answers with the call's result, as JSON."""
    ports.answers["find_books"] = _ok(
        FindBooksResult(books=[_DUNE], counts=ShelfCounts({"7": 1}))
    )

    response = finder.get("/shelves/7/books?genre=fiction&title=Dune", headers=_AUTH)

    assert response.status_code == 200
    assert response.json() == {
        "books": [
            {
                "ref_id": "1",
                "name": "Dune",
                "genre": "fiction",
                "dimensions": {"width_mm": 108, "height_mm": 174},
            }
        ],
        "counts": {"7": 1},
    }
    ((name, body, token),) = ports.calls
    assert name == "find_books"
    assert token == _TOKEN
    assert body == FindBooksArgs(ref_id="7", genre=Genre.FICTION, title="Dune")


def test_a_get_takes_a_list_as_the_same_argument_several_times(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """All of them, as the schema says, and a list of one from a single one."""
    ports.answers["find_books"] = _ok(FindBooksResult(books=[], counts=ShelfCounts()))

    finder.get(
        "/shelves/7/books?genre=fiction&keywords=sand&keywords=worms", headers=_AUTH
    )
    finder.get("/shelves/7/books?genre=fiction&keywords=sand", headers=_AUTH)

    assert [body for _, body, _ in ports.calls] == [
        FindBooksArgs(ref_id="7", genre=Genre.FICTION, keywords=["sand", "worms"]),
        FindBooksArgs(ref_id="7", genre=Genre.FICTION, keywords=["sand"]),
    ]


def test_a_get_with_missing_arguments_is_a_bad_request(finder: TestClient) -> None:
    """The genre is required."""
    response = finder.get("/shelves/7/books", headers=_AUTH)

    assert response.status_code == 400
    assert response.text == "Invalid arguments"


def test_a_get_with_arguments_that_make_no_sense_is_a_bad_request(
    finder: TestClient,
) -> None:
    """Not an error of the gateway."""
    response = finder.get("/shelves/7/books?genre=poetry", headers=_AUTH)

    assert response.status_code == 400


def test_a_post_takes_its_arguments_from_the_body_and_the_path(
    ports: _GatewayPorts, poster: TestClient
) -> None:
    """The path's id wins over the body's."""
    ports.answers["find_books"] = _ok(FindBooksResult(books=[], counts=ShelfCounts()))

    response = poster.post(
        "/shelves/7/books", json={"genre": "history", "ref_id": "9"}, headers=_AUTH
    )

    assert response.status_code == 200
    assert ports.calls[0][1] == FindBooksArgs(ref_id="7", genre=Genre.HISTORY)


@pytest.mark.parametrize("body", [b"", b"{not json", b'{"genre": "poetry"}', b"[]"])
def test_a_post_with_a_body_that_makes_no_sense_is_a_bad_request(
    poster: TestClient, body: bytes
) -> None:
    """An empty body, bad JSON, a bad value, or JSON that is not an object."""
    response = poster.post("/shelves/7/books", content=body, headers=_AUTH)

    assert response.status_code == 400


def test_a_failed_call_is_a_bad_gateway(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """With what the API said."""
    ports.answers["find_books"] = ApiResponse(
        status_code=HTTPStatus.NOT_FOUND,
        parsed=ErrorResponse(reason="no-shelf", detail="No shelf 7"),
    )

    response = finder.get("/shelves/7/books?genre=fiction", headers=_AUTH)

    assert response.status_code == 502
    assert response.json() == {
        "status": 404,
        "response": {"reason": "no-shelf", "detail": "No shelf 7"},
    }


def test_a_slow_call_is_a_gateway_timeout(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """The API did not answer in time."""
    ports.answers["find_books"] = httpx.ReadTimeout("slow")

    response = finder.get("/shelves/7/books?genre=fiction", headers=_AUTH)

    assert response.status_code == 504


def test_an_unexpected_result_is_a_server_error(
    ports: _GatewayPorts, finder: TestClient
) -> None:
    """The client and the gateway disagree."""
    ports.answers["find_books"] = _ok(ShelfCounts())

    response = finder.get("/shelves/7/books?genre=fiction", headers=_AUTH)

    assert response.status_code == 500
    assert response.text == "Unexpected response type"


def test_a_call_with_no_result_answers_null(ports: _GatewayPorts) -> None:
    """Whatever the API sent back."""
    ports.answers["remove_book"] = _ok(None)
    _, app = _attached(_Gateway.delete(remove_book), ports)

    with TestClient(app) as client:
        response = client.delete("/shelves/7/books", headers=_AUTH)

    assert response.status_code == 200
    assert response.json() is None
    assert ports.calls[0][1] == RemoveBookArgs(ref_id="7")


def test_a_call_with_no_arguments_is_sent_the_unset_marker(
    ports: _GatewayPorts,
) -> None:
    """Whatever the request carried."""
    ports.answers["count"] = _ok(ShelfCounts({"7": 3}))
    _, app = _attached(_Gateway.post(count_books), ports, "/shelves/count")

    with TestClient(app) as client:
        response = client.post("/shelves/count", content=b"junk", headers=_AUTH)

    assert response.status_code == 200
    assert response.json() == {"7": 3}
    assert isinstance(ports.calls[0][1], Unset)


# What the gateway says about itself.


def test_the_description_is_the_calls_doc_up_to_its_arguments(
    ports: _GatewayPorts,
) -> None:
    """Or nothing, for a call with no doc."""
    finder, _ = _attached(_Gateway.get(find_books), ports)

    async def undocumented(
        *, client: SampleClient, body: Unset
    ) -> ApiResponse[ErrorResponse | ShelfCounts]:
        return await count_books(client=client, body=body)

    counter, _ = _attached(_Gateway.get(undocumented), ports)

    assert finder._description() == (
        "Find books on a shelf.\n\nIt finds them by genre."
    )
    assert counter._description() == ""


def test_a_get_documents_its_arguments_as_query_parameters(
    ports: _GatewayPorts,
) -> None:
    """Next to the path's, and with no body."""
    method, _ = _attached(_Gateway.get(find_books), ports)

    path = method.get_openapi_path()

    names = [p["name"] for p in path["parameters"]]
    assert names[0] == "shelves___ref_id"
    assert "genre" in names
    assert "requestBody" not in path
    assert path["tags"] == ["shelves"]
    assert path["security"] == [{"BearerAuth": []}]
    assert path["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/FindBooksResult"
    }
    assert set(path["responses"]) == {"200", "400", "401", "500", "502", "504"}


def test_a_post_documents_its_arguments_as_a_body(ports: _GatewayPorts) -> None:
    """With only the path's parameters."""
    method, _ = _attached(_Gateway.post(find_books), ports)

    path = method.get_openapi_path()

    assert [p["name"] for p in path["parameters"]] == ["shelves___ref_id"]
    assert path["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/FindBooksArgs"
    }


def test_a_call_with_no_result_or_payload_documents_an_empty_answer(
    ports: _GatewayPorts,
) -> None:
    """And no body to send."""
    method, _ = _attached(_Gateway.delete(remove_book), ports, "/books")

    path = method.get_openapi_path()

    assert path["responses"]["200"] == {
        "description": "Successful response / Empty body"
    }
    assert "requestBody" not in path
    assert "parameters" not in path


def test_a_method_must_be_attached_to_be_documented(ports: _GatewayPorts) -> None:
    """Its tag is the resource it is attached to."""
    method = _Gateway.get(find_books)(
        ports, SampleGlobalProperties(), SampleServiceProperties()
    )

    with pytest.raises(Exception, match="Tag is None"):
        method.get_openapi_path()


def test_the_components_are_the_errors_and_the_schemas(
    ports: _GatewayPorts,
) -> None:
    """A GET's arguments are not a component, a POST's are."""
    getter, _ = _attached(_Gateway.get(find_books), ports)
    poster, _ = _attached(_Gateway.post(find_books), ports)

    get_components = getter.get_openapi_components()
    post_components = poster.get_openapi_components()

    assert set(OPENAPI_ERROR_RESPONSES) <= set(get_components)
    assert "FindBooksResult" in get_components
    assert "FindBooksArgs" not in get_components
    assert "FindBooksArgs" in post_components


@attr.define
class _Nested:
    """Arguments and results whose lists hold unions."""

    maybe_pages: list[int | None]
    either: list[int | str]
    pages_or_name: int | str
    cover: bytes


@attr.s
class _Untyped:
    """An attrs class with a field that says no type."""

    name = attr.ib()  # type: ignore[var-annotated]


def test_a_list_of_unions_is_described_by_its_members() -> None:
    parameters = {
        p["name"]: p["schema"] for p in _build_query_parameters(_Nested, Unset)
    }
    schema = _build_openapi_schemas_for_type(_Nested, Unset)["_Nested"]["properties"]

    assert parameters["maybe_pages"] == {"type": "array", "items": {"type": "integer"}}
    assert schema["maybe_pages"] == {"type": "array", "items": {"type": "integer"}}
    assert schema["either"] == {
        "type": "array",
        "items": {"anyOf": [{"type": "integer"}, {"type": "string"}]},
    }
    assert schema["cover"] == {"type": "string"}
    assert schema["pages_or_name"] == {
        "anyOf": [{"type": "integer"}, {"type": "string"}]
    }


def test_a_field_with_no_type_is_left_out() -> None:
    """There is nothing to say of it."""
    assert _build_query_parameters(_Untyped, Unset) == []
    assert (
        _build_openapi_schemas_for_type(_Untyped, Unset)["_Untyped"]["properties"] == {}
    )


def test_the_hints_see_the_models_of_the_package(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A generated model names its siblings only under `TYPE_CHECKING`."""
    package = types.ModuleType("_sample_models")
    package.Shelf = Dimensions  # type: ignore[attr-defined]
    package.not_a_type = 3  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "_sample_models", package)

    # The name, as a generated model writes it, of a type defined nowhere here.
    sibling = "Shelf"

    @attr.define
    class _UsesASibling:
        __module__ = "_sample_models.uses"
        shelf: sibling  # type: ignore[valid-type]

    assert _resolve_attrs_hints(_UsesASibling) == {"shelf": Dimensions}


def test_a_model_of_no_loaded_package_uses_only_its_own_names() -> None:
    """There are no siblings to add."""

    @attr.define
    class _Alone:
        __module__ = "_no_such_package.alone"
        pages: int

    assert _resolve_attrs_hints(_Alone) == {"pages": int}


def test_hints_that_cannot_be_worked_out_are_none() -> None:
    @attr.define
    class _Broken:
        pages: "int | 3"  # type: ignore[valid-type]

    assert _resolve_attrs_hints(_Broken) == {}


def test_a_path_parameter_of_the_arguments_own_name_is_kept(
    ports: _GatewayPorts,
) -> None:
    """Only `<resource>___<name>` is cut down to the name."""
    ports.answers["find_books"] = _ok(FindBooksResult(books=[], counts=ShelfCounts({})))
    _, app = _attached(_Gateway.get(find_books), ports, "/shelves/{ref_id}/books")

    with TestClient(app) as client:
        response = client.get("/shelves/7/books?genre=fiction", headers=_AUTH)

    assert response.status_code == 200
    ((_, body, _),) = ports.calls
    assert body == FindBooksArgs(ref_id="7", genre=Genre.FICTION)

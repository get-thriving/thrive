"""Tests for the Web API app form, mostly on the sample app."""

import asyncio
import dataclasses
import json
import logging
import types
from datetime import date
from typing import Any, Final, ForwardRef

import pytest
import uvicorn
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient
from jupiter.framework.appform.webapi.appform import (
    WebApiAppForm,
    _build_composite_field,
)
from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiExceptionHandler,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationResult,
)
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.telemetry.log_context import current_log_context
from jupiter.framework.testing import sample_app
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.rename_book import RenameBookArgs
from jupiter.framework.testing.sample.shelve_book import ShelveBookArgs
from jupiter.framework.testing.sample_app.guestbook.sign_guestbook import (
    SignGuestbookArgs,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from jupiter.framework.testing.sample_app.shelving.shelve_book import ShelveBookUseCase
from jupiter.framework.testing.sample_app_support import SampleCall
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.testing.sample_web_api_app import (
    SAMPLE_VERSION_HEADER,
    SampleWebApi,
    sample_web_api_app,
)
from jupiter.framework.value import EnumValue, SecretValue, secret_value
from starlette.requests import Request
from starlette.responses import Response

_LOGGER = logging.getLogger("jupiter.test.webapi_appform")
_TRACE: Final[str] = "aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"


class _ShelfNotFoundError(EntityNotFoundError):
    """A kind of not found the app has no handler of its own for."""


def _request(trace_header: str | None) -> Request:
    headers = (
        []
        if trace_header is None
        else [(TRACE_ID_HEADER.lower().encode(), trace_header.encode())]
    )
    return Request({"type": "http", "headers": headers, "method": "GET", "path": "/"})


async def _logging_endpoint(request: Request) -> Response:
    """What the app does under the middleware: log, and say what it was logged under."""
    _ = request
    _LOGGER.info("handling")
    return Response(json.dumps(current_log_context()))


def test_the_log_context_middleware_binds_the_clients_trace_id(
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Every request is logged under the trace id its client sent."""
    with caplog.at_level(logging.INFO, logger=_LOGGER.name):
        response = asyncio.run(
            WebApiAppForm._log_context_middleware(
                None,  # type: ignore[arg-type]
                _request(_TRACE),
                _logging_endpoint,  # type: ignore[arg-type]
            )
        )

    assert json.loads(response.body) == {"trace_id": _TRACE}
    assert [r.getMessage() for r in caplog.records] == ["handling"]
    assert current_log_context() == {}


def test_the_log_context_middleware_makes_one_up_when_there_is_none() -> None:
    """A request with no trace id gets a fresh, well formed one."""
    response = asyncio.run(
        WebApiAppForm._log_context_middleware(
            None,  # type: ignore[arg-type]
            _request(None),
            _logging_endpoint,  # type: ignore[arg-type]
        )
    )

    trace_id = json.loads(response.body)["trace_id"]
    assert TraceId.from_header_or_new(trace_id) == TraceId(trace_id)


# The app form on the sample app, through a test client.


class _ClosedGlobalProperties(SampleGlobalProperties):
    """Global properties under which nothing is allowed."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        """Nothing."""
        return False


_PASSWORD: Final[str] = "b"  # nosec B105 - not a real password

_SHELVE_DUNE: Final[dict[str, object]] = {
    "name": "Dune",
    "genre": "fiction",
    "isbn": None,
    "pages": 412,
    "keywords": ["sand"],
}


@pytest.fixture()
def web_api() -> SampleWebApi:
    """The sample app's Web API."""
    return sample_web_api_app()


@pytest.fixture()
def client(web_api: SampleWebApi) -> TestClient:
    """A client of the sample app's Web API, which answers errors as the app does."""
    return TestClient(web_api.app.asgi_app(), raise_server_exceptions=False)


def _signed_in_as(web_api: SampleWebApi, reader: str) -> dict[str, str]:
    token = web_api.stamper.stamp_for_general_long(EntityId(reader))
    return {"Authorization": f"Bearer {token.to_ext().auth_token_str}"}


def test_every_use_case_but_the_jobs_is_a_post_route(web_api: SampleWebApi) -> None:
    """Jobs run in their own processes; everything else is a POST of its own."""
    routes = {
        route.path: route.methods
        for route in web_api.app.asgi_app().routes
        if isinstance(route, APIRoute)
    }

    assert {path for path, methods in routes.items() if methods == {"POST"}} == {
        "/count-shelf",
        "/greet-guest",
        "/rename-book",
        "/shelve-book",
        "/sign-guestbook",
        "/simple-login",
    }


def test_use_cases_the_global_properties_do_not_allow_have_no_route() -> None:
    """What could never run is not offered."""
    web_api = sample_web_api_app(_ClosedGlobalProperties())

    assert web_api.app._use_case_commands == {}


def test_healthz_says_the_app_is_up(client: TestClient) -> None:
    """With nothing more."""
    response = client.get("/healthz")

    assert (response.status_code, response.json()) == (200, None)


def test_simple_login_is_not_there_unless_the_app_has_it(client: TestClient) -> None:
    """The framework knows of no users: an app that has them overrides it."""
    response = client.post(
        "/simple-login", data={"username": "a", "password": _PASSWORD}
    )

    assert response.status_code == 501


def test_every_answer_has_the_apps_headers(client: TestClient) -> None:
    """The app adds its headers to everything, errors too."""
    assert client.get("/healthz").headers[SAMPLE_VERSION_HEADER] == "1.2.3"
    assert client.post("/shelve-book", json={}).headers[SAMPLE_VERSION_HEADER] == (
        "1.2.3"
    )


def test_the_app_is_made_once_whatever_asks_for_it(web_api: SampleWebApi) -> None:
    """Asking twice does not add the middlewares twice."""
    app = web_api.app.asgi_app()
    middlewares = len(app.user_middleware)

    assert web_api.app.asgi_app() is app
    assert len(app.user_middleware) == middlewares == 3


def test_a_guest_read_is_open_to_anyone(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """With no token, the use case runs for a guest."""
    response = client.post("/greet-guest", json={})

    assert (response.status_code, response.json()) == (
        200,
        {"greeting": "Hello, guest"},
    )


def test_a_guest_read_knows_a_signed_in_reader(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """With a token, it knows who it is for."""
    response = client.post("/greet-guest", json={}, headers=_signed_in_as(web_api, "7"))

    assert response.json() == {"greeting": "Hello, reader 7"}


def test_a_guest_read_treats_a_bad_token_as_none(client: TestClient) -> None:
    """A guest use case does not need the token, so a bad one is not an error."""
    response = client.post(
        "/greet-guest", json={}, headers={"Authorization": "Bearer junk"}
    )

    assert response.json() == {"greeting": "Hello, guest"}


def test_a_guest_mutation_runs_and_answers_nothing(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """A mutation with no result answers with an empty body."""
    response = client.post("/sign-guestbook", json={"message": "Lovely"})

    assert (response.status_code, response.json()) == (200, None)
    assert web_api.ledger.calls == [
        SampleCall("SignGuestbookUseCase", "guest", SignGuestbookArgs("Lovely"))
    ]


def test_a_signed_in_mutation_decodes_its_args_and_encodes_its_result(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """From JSON to the use case's args, and from its result back to JSON."""
    response = client.post(
        "/shelve-book", json=_SHELVE_DUNE, headers=_signed_in_as(web_api, "7")
    )

    assert response.status_code == 200
    assert response.json() == {"ref_id": "1", "name": "Dune", "isbn": None}
    assert web_api.ledger.calls == [
        SampleCall(
            "ShelveBookUseCase",
            "reader:7",
            ShelveBookArgs(
                name=BookName("Dune"),
                genre=Genre.FICTION,
                isbn=None,
                pages=412,
                keywords=["sand"],
            ),
        )
    ]


def test_a_signed_in_mutation_is_recorded(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """With who did it, from where, and with what."""
    client.post("/shelve-book", json=_SHELVE_DUNE, headers=_signed_in_as(web_api, "7"))

    [record] = web_api.recorder.records
    assert (record.name, record.context_str, record.source) == (
        "ShelveBookUseCase",
        "reader:7",
        "sample-tests",
    )
    assert record.args == _SHELVE_DUNE
    assert record.result == MutationInvocationResult.SUCCESS


def test_a_signed_in_mutation_takes_update_actions(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """What to change, and what to leave."""
    client.post(
        "/rename-book",
        json={
            "ref_id": "1",
            "name": {"should_change": True, "value": "Emma"},
            "isbn": {"should_change": False},
        },
        headers=_signed_in_as(web_api, "7"),
    )

    [call] = web_api.ledger.calls
    assert isinstance(call.args, RenameBookArgs)
    assert call.args.ref_id == EntityId("1")
    assert call.args.name.should_change
    assert call.args.name.just_the_value == BookName("Emma")
    assert not call.args.isbn.should_change


def test_a_signed_in_read_runs_for_the_reader(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """And reads are not recorded."""
    response = client.post(
        "/count-shelf",
        json={"genre": "history", "genres": [], "include_lent": False},
        headers=_signed_in_as(web_api, "7"),
    )

    assert response.json() == {"count": 3}
    assert [c.context for c in web_api.ledger.calls] == ["reader:7"]
    assert web_api.recorder.records == []


def test_a_signed_in_use_case_with_no_token_is_unauthorized(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """The app's session builder refuses it before the use case runs."""
    response = client.post("/shelve-book", json=_SHELVE_DUNE)

    assert response.status_code == 401
    assert web_api.ledger.calls == []


def test_a_signed_in_use_case_with_a_bad_token_asks_for_a_new_one(
    client: TestClient,
) -> None:
    """An invalid token is answered with an upgrade required."""
    response = client.post(
        "/shelve-book", json=_SHELVE_DUNE, headers={"Authorization": "Bearer junk"}
    )

    assert response.status_code == 426
    assert response.json()["reason"] == "Your session token seems to be invalid"


def test_args_that_do_not_decode_are_unprocessable(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """Says what could not be decoded, and the use case does not run."""
    response = client.post(
        "/shelve-book", json={"name": "Dune"}, headers=_signed_in_as(web_api, "7")
    )

    assert response.status_code == 422
    assert response.json()["detail"][0]["msg"] == (
        "Expected value of type ShelveBookArgs to have field genre"
    )
    assert web_api.ledger.calls == []


def test_a_body_that_is_not_json_is_unprocessable(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """And it is said so."""
    response = client.post(
        "/shelve-book", content=b"Dune", headers=_signed_in_as(web_api, "7")
    )

    assert response.status_code == 422
    assert response.json()["reason"] == "Expected JSON body, but none was found"


@pytest.mark.parametrize(
    ("error", "status"),
    [
        (EntityNotFoundError("no shelf"), 404),
        (_ShelfNotFoundError("no shelf"), 404),
        (ShelfJammedError("shelf 3"), 409),
    ],
)
def test_what_a_use_case_raises_is_answered_by_its_handler(
    web_api: SampleWebApi, client: TestClient, error: Exception, status: int
) -> None:
    """The standard handlers, the app's own, and those of what an error is a kind of."""
    web_api.ledger.fail_next_with(error)

    response = client.post(
        "/shelve-book", json=_SHELVE_DUNE, headers=_signed_in_as(web_api, "7")
    )

    assert response.status_code == status


def test_an_error_nothing_handles_is_a_server_error(
    web_api: SampleWebApi, client: TestClient
) -> None:
    """And it is recorded as a failure."""
    web_api.ledger.fail_next_with(KeyError("cloth"))

    response = client.post(
        "/shelve-book", json=_SHELVE_DUNE, headers=_signed_in_as(web_api, "7")
    )

    assert response.status_code == 500
    [record] = web_api.recorder.records
    assert record.result == MutationInvocationResult.FAILURE


def test_the_docs_are_served_when_the_app_is_not_live(client: TestClient) -> None:
    """A live app hides them; the sample app is not live."""
    assert client.get("/docs").status_code == 200
    assert client.get("/redoc").status_code == 200


def _openapi(client: TestClient) -> dict[str, Any]:  # type: ignore[explicit-any]
    openapi: dict[str, Any] = client.get("/openapi.json").json()  # type: ignore[explicit-any]
    return openapi


def test_the_openapi_has_a_path_per_use_case_and_none_for_the_rest(
    client: TestClient,
) -> None:
    """Health checks and logging in are not part of the API the clients use."""
    assert set(_openapi(client)["paths"]) == {
        "/count-shelf",
        "/greet-guest",
        "/rename-book",
        "/shelve-book",
        "/sign-guestbook",
    }


def test_the_openapi_of_a_use_case_says_how_to_call_it(client: TestClient) -> None:
    """Its name, tag, docs, and the schemas of what goes in and what comes out."""
    shelve = _openapi(client)["paths"]["/shelve-book"]["post"]

    assert shelve["operationId"] == "shelveBook"
    assert shelve["summary"] == "Put a book on a shelf."
    assert shelve["tags"] == ["book-shelving"]
    assert shelve["requestBody"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ShelveBookArgs"
    }
    assert shelve["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/ShelveBookResult"
    }


def test_the_openapi_of_a_use_case_with_no_result_has_an_empty_answer(
    client: TestClient,
) -> None:
    """There is no schema for nothing."""
    rename = _openapi(client)["paths"]["/rename-book"]["post"]

    assert rename["responses"]["200"] == {
        "description": "Successful response / Empty body"
    }


def test_the_openapi_says_which_use_cases_need_signing_in(client: TestClient) -> None:
    """A guest use case has no security; a signed in one has the token."""
    paths = _openapi(client)["paths"]

    assert paths["/greet-guest"]["post"]["security"] == []
    assert paths["/sign-guestbook"]["post"]["security"] == []
    assert paths["/shelve-book"]["post"]["security"] == [{"OAuth2PasswordBearer": []}]
    assert paths["/count-shelf"]["post"]["security"] == [{"OAuth2PasswordBearer": []}]
    assert _openapi(client)["components"]["securitySchemes"] == {
        "OAuth2PasswordBearer": {
            "type": "oauth2",
            "flows": {"password": {"tokenUrl": "/simple-login", "scopes": {}}},
        }
    }


def test_the_openapi_lists_the_errors_by_status(client: TestClient) -> None:
    """Every handler's error, the app's own too, under its status."""
    responses = _openapi(client)["paths"]["/shelve-book"]["post"]["responses"]

    assert {
        status: response["description"]
        for status, response in responses.items()
        if status != "200"
    } == {
        "400": "Error response for EntityAlreadyExistsError",
        "401": "Error response for ExpiredAuthTokenError",
        "404": "Error response for EntityNotFoundError",
        "406": "Error response for UnavailableGloballyError, "
        "UnavailableForComponentError, UnavailableForContextError",
        "409": "Error response for ShelfJammedError",
        "422": "Error response for JSONDecodeError, InputValidationError, "
        "MultiInputValidationError, RealmDecodingError",
        "426": "Error response for InvalidAuthTokenError",
    }


def test_the_openapi_has_a_schema_for_every_kind_of_thing(client: TestClient) -> None:
    """Enums, atomic values, entities, args and results, and the error answer."""
    schemas = _openapi(client)["components"]["schemas"]

    assert schemas["Genre"]["enum"] == ["fiction", "history", "science"]
    assert schemas["Isbn"]["type"] == "string"
    assert schemas["ShelveBookArgs"]["required"] == [
        "name",
        "genre",
        "pages",
        "keywords",
    ]
    assert schemas["ShelveBookArgs"]["properties"]["keywords"] == {
        "type": "array",
        "items": {"title": "Keywords", "type": "string"},
    }
    assert schemas["RenameBookArgs"]["properties"]["name"]["required"] == [
        "should_change"
    ]
    assert schemas["Shelf"]["properties"]["library_ref_id"] == {
        "title": "Library RefId",
        "type": "string",
    }
    assert "ErrorResponse" in schemas
    assert "GreetGuestArgs" in schemas


def test_the_openapi_is_built_once(web_api: SampleWebApi) -> None:
    """The second ask gets what the first built."""
    assert web_api.app._custom_openapi() is web_api.app._custom_openapi()


def test_the_config_root_must_say_how_to_run_each_kind_of_use_case() -> None:
    with pytest.raises(
        Exception, match="Could not find GuestMutationCommand in _empty"
    ):
        sample_web_api_app(config_root=types.ModuleType("_empty"))


class _OwnNotFoundHandler(
    WebApiExceptionHandler[
        SampleGlobalProperties, SampleServiceProperties, EntityNotFoundError
    ]
):
    """An app's own handler of what the app form already handles."""

    @staticmethod
    def get_status_code() -> int:
        return 418

    def get_detail(self, exception: EntityNotFoundError) -> WebApiError:
        return WebApiError.simple("Not here", str(exception))


def test_the_app_forms_own_handlers_are_kept_over_an_apps() -> None:
    """For what the app form already handles, the app's handler is passed over."""
    own_handlers = types.ModuleType("_own_handlers")
    _OwnNotFoundHandler.__module__ = own_handlers.__name__
    own_handlers._OwnNotFoundHandler = _OwnNotFoundHandler  # type: ignore[attr-defined]

    app = sample_web_api_app(None, None, own_handlers).app

    assert not isinstance(
        app._exception_handlers[EntityNotFoundError], _OwnNotFoundHandler
    )


def test_a_use_case_and_an_error_are_added_once(web_api: SampleWebApi) -> None:
    with pytest.raises(Exception, match="already added"):
        web_api.app._add_use_case_type(ShelveBookUseCase, sample_app)  # type: ignore[arg-type]
    with pytest.raises(Exception, match="already added"):
        web_api.app._add_exception_handler(EntityNotFoundError, _OwnNotFoundHandler)  # type: ignore[arg-type]


async def test_running_serves_the_app_on_the_host_and_port(
    web_api: SampleWebApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With the app form's own logging, not uvicorn's."""
    served: list[uvicorn.Config] = []

    async def _serve(server: uvicorn.Server) -> None:
        served.append(server.config)

    monkeypatch.setattr(uvicorn.Server, "serve", _serve)

    await web_api.app.run([])

    (config,) = served
    assert (config.host, config.port) == (web_api.app.host, web_api.app.port)
    assert config.log_config is None


@dataclasses.dataclass
class _Shapes:
    """Fields of the shapes the schema builder knows, and some it does not."""

    weight: float
    due: date
    later: list["Genre"]
    pair: tuple[int, int]
    odd: _ShelfNotFoundError


def _field(name: str) -> "dataclasses.Field[Any]":  # type: ignore[explicit-any]
    return next(f for f in dataclasses.fields(_Shapes) if f.name == name)


def test_the_schema_of_a_primitive_is_its_json_type() -> None:
    assert _build_composite_field(_field("weight"), float) == {
        "title": "Weight",
        "type": "number",
    }
    assert _build_composite_field(_field("due"), date) == {
        "title": "Due",
        "type": "string",
    }


def test_a_type_named_ahead_of_its_definition_is_a_reference() -> None:
    assert _build_composite_field(_field("later"), list[ForwardRef("Genre")]) == {  # type: ignore[arg-type,misc]
        "type": "array",
        "items": {"$ref": "#/components/schemas/Genre"},
    }


@pytest.mark.parametrize(
    ("name", "field_type"), [("pair", tuple[int, int]), ("odd", _ShelfNotFoundError)]
)
def test_a_field_the_schema_cannot_say_is_refused(  # type: ignore[explicit-any]
    name: str, field_type: Any
) -> None:
    with pytest.raises(Exception, match=f"Invalid field {name}"):
        _build_composite_field(_field(name), field_type)


@secret_value
class _LoanPin(SecretValue):
    """The pin a reader borrows with."""

    the_pin: str


def test_the_openapi_has_a_schema_for_each_secret_value(
    web_api: SampleWebApi, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A string, which says nothing of what it holds."""
    registry = web_api.app._realm_codec_registry
    all_registered = registry.get_all_registered_types

    def _with_a_pin(base: type, realm: type) -> object:
        if base is SecretValue:
            return [_LoanPin]
        return all_registered(base, realm)

    monkeypatch.setattr(registry, "get_all_registered_types", _with_a_pin)

    schemas = _openapi(TestClient(web_api.app.asgi_app()))["components"]["schemas"]

    assert schemas["_LoanPin"] == {
        "title": "_LoanPin",
        "description": "The pin a reader borrows with.",
        "type": "string",
    }

"""Tests for the REST method base class."""

from typing import Any

from fastapi import FastAPI, Request, Response
from jupiter.framework.service.rest.method import RestMethod
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from starlette.testclient import TestClient


class _Echo(RestMethod[SamplePorts, SampleGlobalProperties, SampleServiceProperties]):
    """Answers with the path it was called at."""

    async def execute(self, request: Request) -> Response:
        return Response(content=f"{self._method} {request.url.path}")

    def _description(self) -> str:
        return "Echoes the path."

    def get_openapi_components(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {}

    def get_openapi_path(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {}


def _echo(verb: str = "GET") -> _Echo:
    build = _Echo.build("PUT" if verb == "PUT" else "GET")
    return build(SamplePorts(), SampleGlobalProperties(), SampleServiceProperties())


def test_a_built_method_has_its_verb_and_no_route_yet() -> None:
    """It is attached later, by its resource."""
    method = _echo("PUT")

    assert method.method_name == "PUT"
    assert method._attached_path is None
    assert method._tag is None


def test_an_attached_method_answers_at_its_path() -> None:
    """With its verb only, tagged by the first of the paths."""
    method = _echo()
    app = FastAPI()

    method.attach_route(app, ["shelves", "books"], "/shelves/books")

    with TestClient(app) as client:
        assert client.get("/shelves/books").text == "GET /shelves/books"
        assert client.post("/shelves/books").status_code == 405
    assert method._tag == "shelves"
    (route,) = [r for r in app.routes if getattr(r, "path", "") == "/shelves/books"]
    assert getattr(route, "description", None) == "Echoes the path."
    assert getattr(route, "summary", None) == "/shelves/books"

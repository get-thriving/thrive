"""Tests for the REST resource base class."""

from typing import Any

import pytest
from fastapi import FastAPI, Request, Response
from jupiter.framework.service.rest.method import RestMethod
from jupiter.framework.service.rest.resource import RestResource
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SamplePorts,
    SampleServiceProperties,
)
from starlette.testclient import TestClient


class _Named(RestMethod[SamplePorts, SampleGlobalProperties, SampleServiceProperties]):
    """Answers with its verb, and documents itself by it."""

    async def execute(self, request: Request) -> Response:
        return Response(content=f"{self._method} {request.path_params}")

    def _description(self) -> str:
        return self._method

    def get_openapi_components(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {f"{self._method}Thing": {"type": "object"}}

    def get_openapi_path(self) -> dict[str, Any]:  # type: ignore[explicit-any]
        return {"summary": f"{self._method} at {self._attached_path}"}


class _Versioned(
    RestResource[SamplePorts, SampleGlobalProperties, SampleServiceProperties]
):
    """A resource under `/v1`."""

    def _build_final_api_path(self, path: str) -> str:
        return f"/v1{path}"


def _shelves() -> _Versioned:
    """Shelves, a shelf by id, and the books on it."""
    build = _Versioned.build(
        "shelves",
        _Named.build("GET"),
        _Versioned.build(
            ":shelves:ref_id",
            _Named.build("GET"),
            _Named.build("DELETE"),
            _Versioned.build("books", _Named.build("PUT")),
        ),
    )
    return build(SamplePorts(), SampleGlobalProperties(), SampleServiceProperties())


@pytest.mark.parametrize("name", ["shelves", "shelf-2", ":ref_id", ":shelves:ref_id"])
def test_a_resource_is_named_or_a_parameter(name: str) -> None:
    """Lowercase words with dashes, or parameters that start with a colon."""
    resource = _Versioned(
        SamplePorts(), SampleGlobalProperties(), SampleServiceProperties(), name, [], []
    )

    assert resource._name == name


@pytest.mark.parametrize(
    "name", ["", "s", "Shelves", "shelves/", ":", "2shelves", ":a-b"]
)
def test_a_resource_refuses_any_other_name(name: str) -> None:
    """Even a one letter name."""
    with pytest.raises(ValueError, match="Invalid resource name"):
        _Versioned(
            SamplePorts(),
            SampleGlobalProperties(),
            SampleServiceProperties(),
            name,
            [],
            [],
        )


def test_building_sorts_methods_from_subresources() -> None:
    """Each builder makes one or the other."""
    shelves = _shelves()

    assert [m.method_name for m in shelves._methods] == ["GET"]
    (shelf,) = shelves._subresources
    assert [m.method_name for m in shelf._methods] == ["GET", "DELETE"]
    assert [r._name for r in shelf._subresources] == ["books"]


def test_attaching_routes_the_whole_tree() -> None:
    """Parameters become path parameters, named by their whole path."""
    shelves = _shelves()
    app = FastAPI()

    shelves.attach_route(app, [])

    with TestClient(app) as client:
        assert client.get("/v1/shelves").text == "GET {}"
        assert client.delete("/v1/shelves/7").text == (
            "DELETE {'shelves___ref_id': '7'}"
        )
        assert client.put("/v1/shelves/7/books").status_code == 200
        assert client.put("/v1/shelves/7").status_code == 405


def test_the_paths_are_documented_for_the_whole_tree() -> None:
    """Each path with the methods at it."""
    shelves = _shelves()
    shelves.attach_route(FastAPI(), [])

    paths = shelves.get_openapi_paths()

    assert paths == {
        "/v1/shelves": {"get": {"summary": "GET at /v1/shelves"}},
        "/v1/shelves/{shelves___ref_id}": {
            "get": {"summary": "GET at /v1/shelves/{shelves___ref_id}"},
            "delete": {"summary": "DELETE at /v1/shelves/{shelves___ref_id}"},
        },
        "/v1/shelves/{shelves___ref_id}/books": {
            "put": {"summary": "PUT at /v1/shelves/{shelves___ref_id}/books"}
        },
    }


def test_the_components_are_those_of_the_whole_tree() -> None:
    """Merged."""
    assert set(_shelves().get_openapi_components()) == {
        "GETThing",
        "DELETEThing",
        "PUTThing",
    }


def test_a_resource_must_be_attached_to_be_documented() -> None:
    """Its paths are not known before."""
    with pytest.raises(Exception, match="no attached path"):
        _shelves().get_openapi_paths()

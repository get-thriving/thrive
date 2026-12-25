"""Tests for the error answer every API documents."""

import jsonschema  # type: ignore[import-untyped]
import pytest
from jupiter.framework.appform.webapi.exception import (
    WebApiError,
    WebApiErrorDetailItem,
)
from jupiter.framework.openapi import OPENAPI_ERROR_RESPONSES


def _validate(answer: object) -> None:
    schema = {
        **OPENAPI_ERROR_RESPONSES["ErrorResponse"],
        "$defs": OPENAPI_ERROR_RESPONSES,
    }
    resolved = {
        **schema,
        "properties": {
            **schema["properties"],
            "detail": {
                "oneOf": [
                    {"type": "string"},
                    {
                        "type": "array",
                        "items": OPENAPI_ERROR_RESPONSES["ErrorDetailItem"],
                    },
                ]
            },
        },
    }
    jsonschema.validate(answer, resolved)


@pytest.mark.parametrize(
    "error",
    [
        WebApiError.simple("Not found", "No book 3"),
        WebApiError.validation(
            "Bad input", loc=["body", "name"], msg="Too long", error_type="value_error"
        ),
        WebApiError.validations(
            "Bad input",
            [WebApiErrorDetailItem(loc=["body", "a"], msg="A", type="value_error")],
        ),
    ],
)
def test_what_the_handlers_answer_is_what_the_api_documents(error: WebApiError) -> None:
    """Every kind of error answer fits the documented schema."""
    _validate(error.to_dict())


def test_an_answer_with_more_than_documented_does_not_fit() -> None:
    """The schema is closed, so a client can rely on it."""
    with pytest.raises(jsonschema.ValidationError):
        _validate({"reason": "x", "detail": "y", "extra": 1})


def test_the_detail_items_point_at_the_documented_item() -> None:
    """The list of details refers to the item schema by name."""
    detail = OPENAPI_ERROR_RESPONSES["ErrorResponse"]["properties"]["detail"]

    assert detail["oneOf"][1]["items"] == {
        "$ref": "#/components/schemas/ErrorDetailItem"
    }

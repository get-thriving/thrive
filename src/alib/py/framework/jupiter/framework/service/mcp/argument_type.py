"""The types that the arguments of the MCP tools are declared with."""

import enum
import types
from typing import (
    Any,
    Literal,
    NotRequired,
    Optional,
    TypedDict,
    Union,
    get_args,
    get_origin,
)

import attr
from jupiter.framework.service.mcp.resource import _to_primitive_type
from jupiter.framework.service.rest.api_gateway_method import (
    WebApiUnsetMarker,
    _decompose_union,
    _resolve_attrs_hints,
)
from pydantic import ConfigDict, with_config


def argument_type(  # type: ignore[explicit-any]
    tp: Any,
    unset_marker: type[WebApiUnsetMarker],
    _within: tuple[type[object], ...] = (),
) -> Any:
    """Map a type of the web API client to one that says what JSON to send for it.

    An object is spelled out field by field, so that a caller that only sees the
    schema knows how to make one. An object within itself is any object.
    """
    origin = get_origin(tp)
    if origin is Union or isinstance(tp, types.UnionType):
        return Union[
            tuple(argument_type(it, unset_marker, _within) for it in get_args(tp))
        ]
    if origin is list:
        return list[argument_type(get_args(tp)[0], unset_marker, _within)]  # type: ignore[misc]
    if isinstance(tp, type) and attr.has(tp):
        return _object_type(tp, unset_marker, _within)
    if _within and isinstance(tp, type) and issubclass(tp, enum.Enum):
        return Literal[tuple(it.value for it in tp)]
    return _to_primitive_type(tp)


def _object_type(  # type: ignore[explicit-any]
    tp: type[attr.AttrsInstance],
    unset_marker: type[WebApiUnsetMarker],
    within: tuple[type[object], ...],
) -> Any:
    names = [it.name for it in attr.fields(tp) if it.name != "additional_properties"]
    if not names or tp in within:
        return dict[str, Any]  # type: ignore[explicit-any]

    hints = _resolve_attrs_hints(tp)
    fields: dict[str, Any] = {}  # type: ignore[explicit-any]
    for name in names:
        has_unset, has_none, clean = _decompose_union(hints[name], unset_marker)
        field: Any = argument_type(clean, unset_marker, (*within, tp))  # type: ignore[explicit-any]
        if has_none:
            field = Optional[field]
        fields[name] = NotRequired[field] if has_unset else field

    object_type: Any = TypedDict(tp.__name__, fields)  # type: ignore
    # A field that is misspelled is an error, rather than silently left out.
    return with_config(ConfigDict(extra="forbid"))(object_type)

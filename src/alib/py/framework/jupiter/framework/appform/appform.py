"""An application form."""

import abc
from collections.abc import Mapping
from typing import Generic, TypeVar, get_args

from jupiter.framework.component_properties import ComponentProperties
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.ports import Ports
from jupiter.framework.service_properties import ServiceProperties

_PortsT = TypeVar("_PortsT", bound=Ports)
_GlobalPropertiesT = TypeVar("_GlobalPropertiesT", bound=GlobalProperties)
_ServicePropertiesT = TypeVar("_ServicePropertiesT", bound=ServiceProperties)
_ComponentPropertiesT = TypeVar("_ComponentPropertiesT", bound=ComponentProperties)
_HandlerT = TypeVar("_HandlerT")


class AppForm(
    abc.ABC,
    Generic[_PortsT, _GlobalPropertiesT, _ServicePropertiesT, _ComponentPropertiesT],
):
    """An application form."""

    _ports: _PortsT
    _global_properties: _GlobalPropertiesT
    _service_properties: _ServicePropertiesT

    def __init__(
        self,
        ports: _PortsT,
        global_properties: _GlobalPropertiesT,
        service_properties: _ServicePropertiesT,
    ) -> None:
        """Constructor."""
        self._ports = ports
        self._global_properties = global_properties
        self._service_properties = service_properties

    @abc.abstractmethod
    async def run(self, argv: list[str]) -> None:
        """Run the application form with the given arguments."""


def handled_exception_type(handler_type: type) -> type[Exception]:
    """The exception an exception handler class handles.

    It is the last type argument of the handler's first base that is an
    exception: the last of the framework's handler bases, which take the global
    and service properties first, and the only one of an app's base that takes
    just the exception.
    """
    for arg in reversed(get_args(handler_type.__orig_bases__[0])):  # type: ignore[attr-defined]
        if isinstance(arg, type) and issubclass(arg, Exception):
            return arg
    raise Exception(f"Could not tell which exception {handler_type.__name__} handles")


def handler_for(
    handlers: Mapping[type[Exception], _HandlerT], exception: Exception
) -> _HandlerT | None:
    """The handler of an exception: the one for its class, or the nearest base's."""
    for klass in type(exception).__mro__:
        handler = handlers.get(klass)
        if handler is not None:
            return handler
    return None

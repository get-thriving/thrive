"""Commands for the webapi app."""

import abc
import functools
import sys
import types
from typing import (
    Any,
    Final,
    Generic,
    Mapping,
    TypeVar,
    cast,
    get_args,
)

import inflection
from fastapi import FastAPI, Request
from jupiter.framework.global_properties import GlobalProperties
from jupiter.framework.realm.realm import RealmCodecRegistry, WebRealm
from jupiter.framework.service_properties import ServiceProperties
from jupiter.framework.use_case import (
    GuestMutationContext,
    GuestMutationUseCase,
    GuestReadonlyContext,
    GuestReadonlyUseCase,
    GuestSession,
    LoggedInMutationContext,
    LoggedInMutationUseCase,
    LoggedInReadonlyContext,
    LoggedInReadonlyUseCase,
    LoggedInSession,
    UseCase,
)
from jupiter.framework.use_case_io import UseCaseArgsBase, UseCaseResultBase

_UseCaseT = TypeVar("_UseCaseT", bound=UseCase[Any, Any, Any, Any, Any, Any, Any])
_GlobalPropertiesT = TypeVar("_GlobalPropertiesT", bound=GlobalProperties)
_ServicePropertiesT = TypeVar("_ServicePropertiesT", bound=ServiceProperties)
_GuestSessionT = TypeVar("_GuestSessionT", bound=GuestSession)
_GuestMutationContextT = TypeVar("_GuestMutationContextT", bound=GuestMutationContext)
_GuestMutationUseCaseT = TypeVar(
    "_GuestMutationUseCaseT",
    bound=GuestMutationUseCase[Any, Any, Any, Any, Any, Any, Any],
)
_GuestReadonlyContextT = TypeVar("_GuestReadonlyContextT", bound=GuestReadonlyContext)
_GuestReadonlyUseCaseT = TypeVar(
    "_GuestReadonlyUseCaseT",
    bound=GuestReadonlyUseCase[Any, Any, Any, Any, Any, Any, Any],
)
_LoggedInSessionT = TypeVar("_LoggedInSessionT", bound=LoggedInSession)
_LoggedInMutationContextT = TypeVar(
    "_LoggedInMutationContextT", bound=LoggedInMutationContext
)
_LoggedInMutationUseCaseT = TypeVar(
    "_LoggedInMutationUseCaseT",
    bound=LoggedInMutationUseCase[Any, Any, Any, Any, Any, Any, Any],
)
_LoggedInReadonlyContextT = TypeVar(
    "_LoggedInReadonlyContextT", bound=LoggedInReadonlyContext
)
_LoggedInReadonlyUseCaseT = TypeVar(
    "_LoggedInReadonlyUseCaseT",
    bound=LoggedInReadonlyUseCase[Any, Any, Any, Any, Any, Any, Any],
)
_UseCaseResultT = TypeVar("_UseCaseResultT", bound=UseCaseResultBase | None)

_STANDARD_CONFIG: Mapping[str, Any] = {
    "response_model_exclude_defaults": True,
}


class Command:
    """The base class for all commands."""


class UseCaseCommand(
    Command, abc.ABC, Generic[_GlobalPropertiesT, _ServicePropertiesT, _UseCaseT]
):
    """A command that is a use case."""

    _global_properties: _GlobalPropertiesT
    _service_properties: _ServicePropertiesT
    _realm_codec_registry: Final[RealmCodecRegistry]
    _args_type: Final[type[UseCaseArgsBase]]
    _result_type: Final[type[UseCaseResultBase | None]]
    _use_case: _UseCaseT
    _root_module: Final[types.ModuleType]

    def __init__(
        self,
        global_properties: _GlobalPropertiesT,
        service_properties: _ServicePropertiesT,
        realm_codec_registry: RealmCodecRegistry,
        use_case: _UseCaseT,
        root_module: types.ModuleType,
    ) -> None:
        """Constructor."""
        self._global_properties = global_properties
        self._service_properties = service_properties
        self._realm_codec_registry = realm_codec_registry
        self._args_type = self._infer_args_class(use_case)
        self._result_type = self._infer_result_class(use_case)
        self._use_case = use_case
        self._root_module = root_module

    @staticmethod
    def _infer_args_class(use_case: _UseCaseT) -> type[UseCaseArgsBase]:
        for base in getattr(use_case.__class__, "__orig_bases__", ()):
            args = get_args(base)
            if len(args) > 0:
                return cast(type[UseCaseArgsBase], args[0])
        raise Exception("No args class found")

    @staticmethod
    def _infer_result_class(use_case: _UseCaseT) -> type[UseCaseResultBase | None]:
        for base in getattr(use_case.__class__, "__orig_bases__", ()):
            args = get_args(base)
            if len(args) > 1:
                return cast(type[UseCaseResultBase | None], args[1])
        raise Exception("No result class found")

    def _build_http_name(self) -> str:
        return inflection.dasherize(
            inflection.underscore(self._use_case.__class__.__name__)
        ).replace("-use-case", "")

    def _build_api_name(self) -> str:
        return self._use_case.__class__.__name__.replace("UseCase", "")

    def _build_operation_id(self) -> str:
        return inflection.camelize(
            self._use_case.__class__.__name__.replace("UseCase", ""), False
        )

    def _build_description(self) -> str:
        return self._use_case.__doc__ or ""

    @functools.cached_property
    def _build_tag(self) -> str:
        def _find_slice_pkg() -> types.ModuleType | None:
            # The first of the use case's module and the packages above it, up to
            # the root module, that says a SLICE_TAG. They are all imported, as the
            # use case is.
            parts = self._use_case.__module__.split(".")
            for end in range(len(parts), 0, -1):
                pkg_name = ".".join(parts[:end])
                pkg_mod = sys.modules[pkg_name]
                if hasattr(pkg_mod, "SLICE_TAG"):
                    return pkg_mod
                if pkg_name == self._root_module.__name__:
                    break
            return None

        if (slice_pkg := _find_slice_pkg()) is not None:
            tag = slice_pkg.SLICE_TAG
            if callable(tag):
                the_one_tag = tag()
            else:
                the_one_tag = str(tag)
        else:
            some_modules = self._use_case.__module__[
                len(self._root_module.__name__) + 1 :
            ].split(".")
            if len(some_modules) == 1:
                the_one_tag = some_modules[0]
            else:
                the_one_tag = some_modules[-2]
        final_tag = inflection.dasherize(the_one_tag)

        return final_tag

    @abc.abstractmethod
    def attach_route(self, app: FastAPI) -> None:
        """Attach the route to the app."""


class GuestMutationCommand(
    UseCaseCommand[_GlobalPropertiesT, _ServicePropertiesT, _GuestMutationUseCaseT],
    abc.ABC,
    Generic[
        _GuestMutationUseCaseT,
        _GlobalPropertiesT,
        _ServicePropertiesT,
        _GuestSessionT,
        _GuestMutationContextT,
        _UseCaseResultT,
    ],
):
    """Base class for commands which do not require authentication."""

    def attach_route(self, app: FastAPI) -> None:
        """Attach the route to the app."""

        @app.post(
            f"/{self._build_http_name()}",
            name=self._build_api_name(),
            summary=self._build_description(),
            description=self._build_description(),
            tags=[self._build_tag],
            **_STANDARD_CONFIG,
        )
        async def do_it(request: Request):  # type: ignore[no-untyped-def]
            session = self._build_session(request)
            args_decoder = self._realm_codec_registry.get_decoder(
                self._args_type, WebRealm
            )

            decoded_args_json = await request.json()
            decoded_args = args_decoder.decode(decoded_args_json)
            result = cast(
                _UseCaseResultT,
                (await self._use_case.execute(session, decoded_args))[1],
            )
            result_encoder = self._realm_codec_registry.get_encoder(
                self._result_type, WebRealm
            )
            encoded_result = result_encoder.encode(result)
            return encoded_result

    @abc.abstractmethod
    def _build_session(self, request: Request) -> _GuestSessionT:
        """Build the session."""


class GuestReadonlyCommand(
    UseCaseCommand[_GlobalPropertiesT, _ServicePropertiesT, _GuestReadonlyUseCaseT],
    abc.ABC,
    Generic[
        _GuestReadonlyUseCaseT,
        _GlobalPropertiesT,
        _ServicePropertiesT,
        _GuestSessionT,
        _GuestReadonlyContextT,
        _UseCaseResultT,
    ],
):
    """Base class for commands which just read and present data."""

    def attach_route(self, app: FastAPI) -> None:
        """Attach the route to the app."""

        @app.post(
            f"/{self._build_http_name()}",
            name=self._build_api_name(),
            summary=self._build_description(),
            description=self._build_description(),
            tags=[self._build_tag],
            **_STANDARD_CONFIG,
        )
        async def do_it(request: Request):  # type: ignore[no-untyped-def]
            session = self._build_session(request)
            args_decoder = self._realm_codec_registry.get_decoder(
                self._args_type, WebRealm
            )
            decoded_args_json = await request.json()
            decoded_args = args_decoder.decode(decoded_args_json)
            result = cast(
                _UseCaseResultT,
                (await self._use_case.execute(session, decoded_args))[1],
            )
            result_encoder = self._realm_codec_registry.get_encoder(
                self._result_type, WebRealm
            )
            encoded_result = result_encoder.encode(result)
            return encoded_result

    @abc.abstractmethod
    def _build_session(self, request: Request) -> _GuestSessionT:
        """Build the session."""


class LoggedInMutationCommand(
    UseCaseCommand[_GlobalPropertiesT, _ServicePropertiesT, _LoggedInMutationUseCaseT],
    abc.ABC,
    Generic[
        _LoggedInMutationUseCaseT,
        _GlobalPropertiesT,
        _ServicePropertiesT,
        _LoggedInSessionT,
        _LoggedInMutationContextT,
        _UseCaseResultT,
    ],
):
    """Base class for commands which require authentication."""

    def attach_route(self, app: FastAPI) -> None:
        """Attach the route to the app."""

        @app.post(
            f"/{self._build_http_name()}",
            name=self._build_api_name(),
            summary=self._build_description(),
            description=self._build_description(),
            tags=[self._build_tag],
            **_STANDARD_CONFIG,
        )
        async def do_it(request: Request):  # type: ignore[no-untyped-def]
            session = self._build_session(request)
            args_decoder = self._realm_codec_registry.get_decoder(
                self._args_type, WebRealm
            )

            decoded_args_json = await request.json()
            decoded_args = args_decoder.decode(decoded_args_json)
            result = cast(
                _UseCaseResultT,
                (await self._use_case.execute(session, decoded_args))[1],
            )
            result_encoder = self._realm_codec_registry.get_encoder(
                self._result_type, WebRealm
            )
            encoded_result = result_encoder.encode(result)
            return encoded_result

    @abc.abstractmethod
    def _build_session(self, request: Request) -> _LoggedInSessionT:
        """Build the session."""


class LoggedInReadonlyCommand(
    UseCaseCommand[_GlobalPropertiesT, _ServicePropertiesT, _LoggedInReadonlyUseCaseT],
    abc.ABC,
    Generic[
        _LoggedInReadonlyUseCaseT,
        _GlobalPropertiesT,
        _ServicePropertiesT,
        _LoggedInSessionT,
        _LoggedInReadonlyContextT,
        _UseCaseResultT,
    ],
):
    """Base class for commands which just read and present data."""

    def attach_route(self, app: FastAPI) -> None:
        """Attach the route to the app."""

        @app.post(
            f"/{self._build_http_name()}",
            name=self._build_api_name(),
            summary=self._build_description(),
            description=self._build_description(),
            tags=[self._build_tag],
            **_STANDARD_CONFIG,
        )
        async def do_it(request: Request):  # type: ignore[no-untyped-def]
            session = self._build_session(request)
            args_decoder = self._realm_codec_registry.get_decoder(
                self._args_type, WebRealm
            )

            decoded_args_json = await request.json()
            decoded_args = args_decoder.decode(decoded_args_json)
            result = cast(
                _UseCaseResultT,
                (await self._use_case.execute(session, decoded_args))[1],
            )
            result_encoder = self._realm_codec_registry.get_encoder(
                self._result_type, WebRealm
            )
            encoded_result = result_encoder.encode(result)
            return encoded_result

    @abc.abstractmethod
    def _build_session(self, request: Request) -> _LoggedInSessionT:
        """Build the session."""

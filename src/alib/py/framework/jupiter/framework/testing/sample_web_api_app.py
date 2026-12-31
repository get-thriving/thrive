"""The sample app as a Web API, for the tests of the Web API app form.

This module is the app's config root: it holds the four kinds of commands as the
app form wants them, generic in the use case and its result, with how each
builds a session from a request. `sample_web_api_app` builds the app form on
the sample app, with an in-memory recorder and a ledger the tests read.
"""

import sys
import types
from dataclasses import dataclass
from typing import Any, Final, Generic, TypeVar

from fastapi import HTTPException, Request
from jupiter.framework.appform.webapi.appform import WebApiAppForm
from jupiter.framework.appform.webapi.commands import (
    GuestMutationCommand,
    GuestReadonlyCommand,
    LoggedInMutationCommand,
    LoggedInReadonlyCommand,
)
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.auth.auth_token_stamper import AuthTokenStamper
from jupiter.framework.base.trace_id import TRACE_ID_HEADER, TraceId
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.progress_reporter.reporters.websocket import (
    WebsocketProgressReporterFactory,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.testing import sample, sample_app
from jupiter.framework.testing.kept_invocation_recorder import (
    KeptMutationInvocationRecorder,
)
from jupiter.framework.testing.sample_app_support import (
    SAMPLE_AUTH_TOKEN_SECRET,
    SampleAppPorts,
    SampleGuestMutationUseCase,
    SampleGuestReadonlyUseCase,
    SampleLedger,
    SampleLoggedInMutationContext,
    SampleLoggedInMutationUseCase,
    SampleLoggedInReadonlyContext,
    SampleLoggedInReadonlyUseCase,
)
from jupiter.framework.testing.sample_context import SampleComponentProperties
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.time_provider import PerRequestTimeProvider, TimeProvider
from jupiter.framework.use_case import (
    GuestMutationContext,
    GuestReadonlyContext,
    GuestSession,
    LoggedInSession,
)
from jupiter.framework.use_case_io import UseCaseResultBase
from starlette.responses import Response
from starlette.status import HTTP_401_UNAUTHORIZED

SAMPLE_VERSION_HEADER: Final[str] = "X-Sample-Version"

_GuestMutationT = TypeVar(  # type: ignore[explicit-any]
    "_GuestMutationT", bound=SampleGuestMutationUseCase[Any, Any]  # type: ignore[explicit-any]
)
_GuestReadonlyT = TypeVar(  # type: ignore[explicit-any]
    "_GuestReadonlyT", bound=SampleGuestReadonlyUseCase[Any, Any]  # type: ignore[explicit-any]
)
_LoggedInMutationT = TypeVar(  # type: ignore[explicit-any]
    "_LoggedInMutationT", bound=SampleLoggedInMutationUseCase[Any, Any]  # type: ignore[explicit-any]
)
_LoggedInReadonlyT = TypeVar(  # type: ignore[explicit-any]
    "_LoggedInReadonlyT", bound=SampleLoggedInReadonlyUseCase[Any, Any]  # type: ignore[explicit-any]
)
_ResultT = TypeVar("_ResultT", bound=UseCaseResultBase | None)


def _auth_token_ext(request: Request) -> AuthTokenExt | None:
    authorization = request.headers.get("Authorization")
    if authorization is None or not authorization.startswith("Bearer "):
        return None
    return AuthTokenExt(authorization.removeprefix("Bearer "))


def _guest_session(request: Request) -> GuestSession:
    return GuestSession(
        component_properties=SampleComponentProperties(),
        trace_id=TraceId.from_header_or_new(request.headers.get(TRACE_ID_HEADER)),
        auth_token_ext=_auth_token_ext(request),
    )


def _logged_in_session(request: Request) -> LoggedInSession:
    auth_token_ext = _auth_token_ext(request)
    if auth_token_ext is None:
        raise HTTPException(status_code=HTTP_401_UNAUTHORIZED, detail="Sign in")
    return LoggedInSession(
        component_properties=SampleComponentProperties(),
        trace_id=TraceId.from_header_or_new(request.headers.get(TRACE_ID_HEADER)),
        auth_token_ext=auth_token_ext,
    )


class SampleWebGuestMutationCommand(
    GuestMutationCommand[
        _GuestMutationT,
        SampleGlobalProperties,
        SampleServiceProperties,
        GuestSession,
        GuestMutationContext,
        _ResultT,
    ],
    Generic[_GuestMutationT, _ResultT],
):
    """A guest mutation, over the web."""

    def _build_session(self, request: Request) -> GuestSession:
        return _guest_session(request)


class SampleWebGuestReadonlyCommand(
    GuestReadonlyCommand[
        _GuestReadonlyT,
        SampleGlobalProperties,
        SampleServiceProperties,
        GuestSession,
        GuestReadonlyContext,
        _ResultT,
    ],
    Generic[_GuestReadonlyT, _ResultT],
):
    """A guest read, over the web."""

    def _build_session(self, request: Request) -> GuestSession:
        return _guest_session(request)


class SampleWebLoggedInMutationCommand(
    LoggedInMutationCommand[
        _LoggedInMutationT,
        SampleGlobalProperties,
        SampleServiceProperties,
        LoggedInSession,
        SampleLoggedInMutationContext,
        _ResultT,
    ],
    Generic[_LoggedInMutationT, _ResultT],
):
    """A reader's mutation, over the web."""

    def _build_session(self, request: Request) -> LoggedInSession:
        return _logged_in_session(request)


class SampleWebLoggedInReadonlyCommand(
    LoggedInReadonlyCommand[
        _LoggedInReadonlyT,
        SampleGlobalProperties,
        SampleServiceProperties,
        LoggedInSession,
        SampleLoggedInReadonlyContext,
        _ResultT,
    ],
    Generic[_LoggedInReadonlyT, _ResultT],
):
    """A reader's read, over the web."""

    def _build_session(self, request: Request) -> LoggedInSession:
        return _logged_in_session(request)


class SampleWebApiAppForm(
    WebApiAppForm[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleServiceProperties,
        SampleComponentProperties,
    ]
):
    """The sample app's Web API."""

    @property
    def api_description(self) -> str:
        """The description."""
        return "The sample library"

    @property
    def api_version(self) -> str:
        """The version."""
        return "1.2.3"

    @property
    def host(self) -> str:
        """Nowhere: the tests do not serve it."""
        return "127.0.0.1"

    @property
    def port(self) -> int:
        """Nowhere: the tests do not serve it."""
        return 0

    @property
    def is_live(self) -> bool:
        """Not live, so it has its docs."""
        return False

    def add_headers_to_response(self, response: Response) -> None:
        """Say the version on every answer."""
        response.headers[SAMPLE_VERSION_HEADER] = self.api_version


@dataclass(frozen=True)
class SampleWebApi:
    """The sample app's Web API, and what the tests read of it."""

    app: SampleWebApiAppForm
    ledger: SampleLedger
    recorder: KeptMutationInvocationRecorder
    stamper: AuthTokenStamper


def sample_web_api_app(
    global_properties: SampleGlobalProperties | None = None,
    config_root: types.ModuleType | None = None,
    *more_roots: types.ModuleType,
) -> SampleWebApi:
    """Build the sample app's Web API, under global properties that allow all by default.

    This module holds its commands unless another config root is given, and its
    use cases and handlers are the sample app's and those of any more roots.
    """
    ledger = SampleLedger()
    recorder = KeptMutationInvocationRecorder()
    stamper = AuthTokenStamper(SAMPLE_AUTH_TOKEN_SECRET, TimeProvider())
    codecs = ModuleExplorerRealmCodecRegistry.build_from_module_root(sample, sample_app)
    app = SampleWebApiAppForm.build_from_module_root(
        SampleAppPorts(ledger),
        global_properties or SampleGlobalProperties(),
        SampleServiceProperties(),
        PerRequestTimeProvider(),
        codecs,
        ModuleExplorerConceptRegistry.build_from_module_root(sample),
        recorder,
        WebsocketProgressReporterFactory(),
        stamper,
        config_root or sys.modules[__name__],
        sample_app,
        *more_roots,
    )
    return SampleWebApi(app, ledger, recorder, stamper)

"""The sample app as a CLI, for the tests of the CLI app form.

This module is the app's config root: it holds the four kinds of commands as the
app form wants them, generic in the use case and its result, with how each
builds a session from what is stored of it. `sample_cli_app` builds the app
form on the sample app, writing to a console a test reads.
"""

import io
import sys
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Generic, TypeVar

from jupiter.framework.appform.cli.appform import CliAppForm
from jupiter.framework.appform.cli.commands import (
    GuestMutationCommand,
    GuestReadonlyCommand,
    LoggedInMutationCommand,
    LoggedInReadonlyCommand,
)
from jupiter.framework.appform.cli.session_storage import SessionInfo, SessionStorage
from jupiter.framework.auth.auth_token_stamper import AuthTokenStamper
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.progress_reporter.reporters.noop import (
    NoOpProgressReporterFactory,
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
from jupiter.framework.time_provider import TimeProvider
from jupiter.framework.use_case import (
    GuestMutationContext,
    GuestReadonlyContext,
    GuestSession,
    LoggedInSession,
)
from jupiter.framework.use_case_io import UseCaseResultBase
from rich.console import Console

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


def _guest_session(session_info: SessionInfo | None) -> GuestSession:
    return GuestSession(
        component_properties=SampleComponentProperties(),
        trace_id=TraceId.new(),
        auth_token_ext=None if session_info is None else session_info.auth_token_ext,
    )


def _logged_in_session(session_info: SessionInfo) -> LoggedInSession:
    return LoggedInSession(
        component_properties=SampleComponentProperties(),
        trace_id=TraceId.new(),
        auth_token_ext=session_info.auth_token_ext,
    )


class SampleCliGuestMutationCommand(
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
    """A guest mutation, from the command line."""

    def _build_session(self, session_info: SessionInfo | None) -> GuestSession:
        return _guest_session(session_info)


class SampleCliGuestReadonlyCommand(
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
    """A guest read, from the command line."""

    def _build_session(self, session_info: SessionInfo | None) -> GuestSession:
        return _guest_session(session_info)


class SampleCliLoggedInMutationCommand(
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
    """A reader's mutation, from the command line."""

    def _build_session(self, session_info: SessionInfo) -> LoggedInSession:
        return _logged_in_session(session_info)


class SampleCliLoggedInReadonlyCommand(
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
    """A reader's read, from the command line."""

    def _build_session(self, session_info: SessionInfo) -> LoggedInSession:
        return _logged_in_session(session_info)


class SampleCliAppForm(
    CliAppForm[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleServiceProperties,
        SampleComponentProperties,
    ]
):
    """The sample app's CLI."""

    @property
    def help_description(self) -> str:
        """The description."""
        return "The sample library"

    @property
    def help_version(self) -> str:
        """The version."""
        return "1.2.3"


@dataclass(frozen=True)
class SampleCli:
    """The sample app's CLI, and what the tests read of it."""

    app: SampleCliAppForm
    ledger: SampleLedger
    recorder: KeptMutationInvocationRecorder
    stamper: AuthTokenStamper
    session_storage: SessionStorage
    output: io.StringIO

    def printed(self) -> str:
        """What the app printed to its console."""
        return self.output.getvalue()


def sample_cli_app(
    directory: Path,
    global_properties: SampleGlobalProperties | None = None,
    config_root: types.ModuleType | None = None,
) -> SampleCli:
    """Build the sample app's CLI, keeping its session in a directory.

    The global properties allow everything, and this module holds the commands,
    unless others are given.
    """
    ledger = SampleLedger()
    recorder = KeptMutationInvocationRecorder()
    stamper = AuthTokenStamper(SAMPLE_AUTH_TOKEN_SECRET, TimeProvider())
    codecs = ModuleExplorerRealmCodecRegistry.build_from_module_root(sample, sample_app)
    session_storage = SessionStorage(directory / "session.json", codecs)
    output = io.StringIO()
    app = SampleCliAppForm.build_from_module_root(
        SampleAppPorts(ledger),
        global_properties or SampleGlobalProperties(),
        SampleServiceProperties(),
        TimeProvider(),
        codecs,
        ModuleExplorerConceptRegistry.build_from_module_root(sample),
        recorder,
        NoOpProgressReporterFactory(),
        stamper,
        Console(file=output, width=120),
        session_storage,
        config_root or sys.modules[__name__],
        sample_app,
    )
    return SampleCli(app, ledger, recorder, stamper, session_storage, output)

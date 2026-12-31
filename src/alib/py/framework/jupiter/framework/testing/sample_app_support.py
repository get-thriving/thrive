"""What the sample app's use cases run with: their ports and their contexts.

The sample app (`jupiter.framework.testing.sample_app`) is a handful of use
cases of every kind on the sample domain, for the tests of the app forms. They
touch no database. Each one notes in the ledger of its ports that it ran, with
what context and what arguments, and raises the error a test queued, if any,
so a test can see what an app form handed to a use case and what it did with
what came back.
"""

import abc
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from jupiter.framework.auth.auth_token import AuthToken
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.ports import Ports
from jupiter.framework.testing.sample_context import SampleComponentProperties
from jupiter.framework.testing.sample_properties import SampleGlobalProperties
from jupiter.framework.use_case import (
    BackgroundMutationContext,
    BackgroundMutationUseCase,
    EmptySession,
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
)
from jupiter.framework.use_case_io import UseCaseArgsBase, UseCaseResultBase
from jupiter.framework.value import EnumValue

_ArgsT = TypeVar("_ArgsT", bound=UseCaseArgsBase)
_ResultT = TypeVar("_ResultT", bound=UseCaseResultBase | None)

# The secret the sample app signs and checks auth tokens with.
SAMPLE_AUTH_TOKEN_SECRET = (
    "the-sample-library-signs-its-tokens-with-this"  # nosec B105 - a test secret
)


@dataclass(frozen=True)
class SampleCall:
    """A use case that ran, in what context and with what arguments."""

    use_case: str
    context: str
    args: UseCaseArgsBase


@dataclass
class SampleLedger:
    """What the sample app's use cases did, and what the next one should raise."""

    calls: list[SampleCall] = field(default_factory=list)
    errors: list[Exception] = field(default_factory=list)

    def fail_next_with(self, error: Exception) -> None:
        """Have the next use case to run raise an error."""
        self.errors.append(error)

    def note(self, use_case: str, context: str, args: UseCaseArgsBase) -> None:
        """Note that a use case ran, and raise what was queued for it."""
        self.calls.append(SampleCall(use_case, context, args))
        if self.errors:
            raise self.errors.pop(0)


@dataclass(frozen=True)
class SampleAppPorts(Ports):
    """The ports of the sample app: its ledger."""

    ledger: SampleLedger


def _reader_of(auth_token: AuthToken) -> str:
    return f"reader:{auth_token.user_ref_id}"


@dataclass(frozen=True)
class SampleLoggedInMutationContext(LoggedInMutationContext):
    """A reader changing something."""

    def as_str(self) -> str:
        """The reader."""
        return _reader_of(self.auth_token)

    def allows(
        self, only_for: list[EnumValue | list[EnumValue]] | None
    ) -> EnumValue | None:
        """A reader may do anything."""
        return None


@dataclass(frozen=True)
class SampleLoggedInReadonlyContext(LoggedInReadonlyContext):
    """A reader looking at something."""

    def as_str(self) -> str:
        """The reader."""
        return _reader_of(self.auth_token)

    def allows(
        self, only_for: list[EnumValue | list[EnumValue]] | None
    ) -> EnumValue | None:
        """A reader may do anything."""
        return None


@dataclass(frozen=True)
class SampleBackgroundMutationContext(BackgroundMutationContext):
    """A job of the library's, run by nobody."""

    def as_str(self) -> str:
        """The job."""
        return "job"

    def allows(
        self, only_for: list[EnumValue | list[EnumValue]] | None
    ) -> EnumValue | None:
        """A job may do anything."""
        return None


class SampleGuestMutationUseCase(
    GuestMutationUseCase[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        GuestSession,
        GuestMutationContext,
        _ArgsT,
        _ResultT,
    ],
    abc.ABC,
    Generic[_ArgsT, _ResultT],
):
    """A change anyone may make, signed in or not."""

    async def _construct_context(
        self, auth_token: AuthToken | None, domain_context: DomainContext
    ) -> GuestMutationContext:
        return GuestMutationContext(
            auth_token=auth_token, domain_context=domain_context
        )


class SampleGuestReadonlyUseCase(
    GuestReadonlyUseCase[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        GuestSession,
        GuestReadonlyContext,
        _ArgsT,
        _ResultT,
    ],
    abc.ABC,
    Generic[_ArgsT, _ResultT],
):
    """A look anyone may take, signed in or not."""

    async def _construct_context(
        self, auth_token: AuthToken | None
    ) -> GuestReadonlyContext:
        return GuestReadonlyContext(auth_token=auth_token)


class SampleLoggedInMutationUseCase(
    LoggedInMutationUseCase[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        LoggedInSession,
        SampleLoggedInMutationContext,
        _ArgsT,
        _ResultT,
    ],
    abc.ABC,
    Generic[_ArgsT, _ResultT],
):
    """A change a reader makes."""

    async def _construct_context(
        self, auth_token: AuthToken, domain_context: DomainContext
    ) -> SampleLoggedInMutationContext:
        return SampleLoggedInMutationContext(
            auth_token=auth_token, domain_context=domain_context
        )


class SampleLoggedInReadonlyUseCase(
    LoggedInReadonlyUseCase[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        LoggedInSession,
        SampleLoggedInReadonlyContext,
        _ArgsT,
        _ResultT,
    ],
    abc.ABC,
    Generic[_ArgsT, _ResultT],
):
    """A look a reader takes."""

    async def _construct_context(
        self, auth_token: AuthToken
    ) -> SampleLoggedInReadonlyContext:
        return SampleLoggedInReadonlyContext(auth_token=auth_token)


class SampleBackgroundMutationUseCase(
    BackgroundMutationUseCase[
        SampleAppPorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        SampleBackgroundMutationContext,
        _ArgsT,
        _ResultT,
    ],
    abc.ABC,
    Generic[_ArgsT, _ResultT],
):
    """A job of the library's."""

    async def _build_domain_context(self, session: EmptySession) -> DomainContext:
        ctx = DomainContext.build_with_no_context_str(
            SampleComponentProperties(),
            TraceId.new(),
            self._time_provider.get_current_time(),
        )
        ctx._set_context_str("job")
        return ctx

    async def _construct_context(
        self, domain_context: DomainContext
    ) -> SampleBackgroundMutationContext:
        return SampleBackgroundMutationContext(domain_context=domain_context)

"""Tests that a use case's logs say which trace and mutation they belong to (ADR 0026)."""

import asyncio
import logging
from collections.abc import Iterator
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, ClassVar, cast
from unittest.mock import AsyncMock, MagicMock

import pytest
import sentry_sdk
from jupiter.framework.auth.auth_token import AuthToken
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.auth.auth_token_stamper import AuthTokenStamper
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.component_properties import UnavailableForComponentError
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.global_properties import UnavailableGloballyError
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationRecord,
)
from jupiter.framework.mutation_inovcation.recorder import MutationInvocationRecorder
from jupiter.framework.ports import DomainPorts
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.progress_reporter.reporters.websocket import (
    WebsocketProgressReporterFactory,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.telemetry.log_context import (
    LogIdentity,
    bind_log_context,
    current_log_context,
)
from jupiter.framework.testing import sample, sample_app
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider
from jupiter.framework.testing.kept_invocation_recorder import (
    KeptMutationInvocationRecorder,
)
from jupiter.framework.testing.sample.book_name import BookName
from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.testing.sample.library import Library
from jupiter.framework.testing.sample.shelve_book import (
    ShelveBookArgs,
    ShelveBookResult,
)
from jupiter.framework.testing.sample_app.dust_shelves import (
    DustShelvesArgs,
    DustShelvesUseCase,
)
from jupiter.framework.testing.sample_app.greet_guest import (
    GreetGuestArgs,
    GreetGuestUseCase,
)
from jupiter.framework.testing.sample_app.guestbook.sign_guestbook import (
    SignGuestbookArgs,
    SignGuestbookUseCase,
)
from jupiter.framework.testing.sample_app.shelving.count_shelf import (
    CountShelfArgs,
    CountShelfResult,
    CountShelfUseCase,
)
from jupiter.framework.testing.sample_app.shelving.shelve_book import (
    ShelveBookUseCase,
)
from jupiter.framework.testing.sample_app_support import (
    SAMPLE_AUTH_TOKEN_SECRET,
    SampleAppPorts,
    SampleLedger,
    SampleLoggedInMutationContext,
    SampleLoggedInReadonlyContext,
)
from jupiter.framework.testing.sample_context import SampleComponentProperties
from jupiter.framework.testing.sample_properties import SampleGlobalProperties
from jupiter.framework.testing.sample_world import AnySampleWorld
from jupiter.framework.time_provider import TimeProvider
from jupiter.framework.use_case import (
    BackgroundMutationUseCase,
    EmptyContext,
    EmptySession,
    GuestSession,
    LoggedInSession,
    MutationUseCase,
    ReadonlyUseCase,
    TransactionalLoggedInMutationUseCase,
    TransactionalLoggedInReadOnlyUseCase,
    UnavailableForContextError,
    guest_mutation_use_case,
    guest_readonly_use_case,
    mutation_use_case,
    readonly_use_case,
)
from jupiter.framework.value import EnumValue

_LOGGER = logging.getLogger("jupiter.test.use_case")


@pytest.fixture(autouse=True)
def _own_sentry_scope() -> Iterator[None]:
    """A use case tags the Sentry scope it runs on; keep that to its own test."""
    with sentry_sdk.isolation_scope():
        yield


class _Seen:
    """What the code a use case ran could see of the log context."""

    def __init__(self) -> None:
        self.context: dict[str, str] = {}


def _context(identity: LogIdentity | None = None) -> SimpleNamespace:
    trace_id, mutation_id = TraceId.new(), MutationId.new()
    return SimpleNamespace(
        trace_id=trace_id,
        mutation_id=mutation_id,
        as_str=lambda: "test",
        log_identity=lambda: identity,
        domain_context=SimpleNamespace(
            trace_id=trace_id, mutation_id=mutation_id, event_source="test"
        ),
    )


_IDENTITY = LogIdentity(user_id="7", tags={"tenant_id": "9"})


class _TestMutation(MutationUseCase):  # type: ignore[type-arg]
    seen: _Seen
    identity: LogIdentity | None = None

    async def _build_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context(self.identity)

    async def _execute(self, progress_reporter: Any, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = progress_reporter, context, args
        self.seen.context = current_log_context()
        _LOGGER.info("inside the mutation")
        return "done"


class _TestBackgroundMutation(BackgroundMutationUseCase):  # type: ignore[type-arg]
    seen: _Seen

    async def _build_domain_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context().domain_context

    async def _construct_context(self, domain_context: Any) -> Any:  # type: ignore[explicit-any]
        return SimpleNamespace(
            trace_id=domain_context.trace_id,
            mutation_id=domain_context.mutation_id,
            as_str=lambda: "test",
            log_identity=lambda: None,
            domain_context=domain_context,
        )

    async def _execute(self, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = context, args
        self.seen.context = current_log_context()
        return "done"


class _TestReadonly(ReadonlyUseCase):  # type: ignore[type-arg]
    seen: _Seen
    identity: LogIdentity | None = None

    async def _build_context(self, session: Any) -> Any:  # type: ignore[explicit-any]
        _ = session
        return _context(self.identity)

    async def _execute(self, context: Any, args: Any) -> str:  # type: ignore[explicit-any]
        _ = context, args
        self.seen.context = current_log_context()
        return "done"


def _mutation_deps() -> list[Any]:  # type: ignore[explicit-any]
    return [
        MagicMock(),  # ports
        MagicMock(),  # global properties
        MagicMock(),  # time provider
        MagicMock(),  # realm codec registry
        MagicMock(),  # concept registry
        AsyncMock(),  # invocation recorder
        MagicMock(),  # progress reporter factory
    ]


def test_a_mutation_runs_and_logs_under_its_trace_and_mutation(
    caplog: pytest.LogCaptureFixture,
) -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    with caplog.at_level(logging.INFO):
        context, result = asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert result == "done"
    assert use_case.seen.context == {
        "trace_id": context.trace_id.the_trace_id,
        "mutation_id": context.mutation_id.the_mutation_id,
        "use_case": "_TestMutation",
    }


def test_the_binding_ends_with_the_use_case() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert current_log_context() == {}


def test_a_failing_mutation_is_still_recorded_and_unbound() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()

    async def explode(*args: Any, **kwargs: Any) -> str:  # type: ignore[explicit-any]
        _ = args, kwargs
        raise RuntimeError("boom")

    use_case._execute = explode  # type: ignore[method-assign]

    with pytest.raises(RuntimeError, match="boom"):
        asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert current_log_context() == {}


def test_a_background_mutation_runs_and_logs_under_its_trace_and_mutation() -> None:
    use_case = _TestBackgroundMutation(*_mutation_deps())
    use_case.seen = _Seen()

    context, result = asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert result == "done"
    assert use_case.seen.context == {
        "trace_id": context.trace_id.the_trace_id,
        "mutation_id": context.mutation_id.the_mutation_id,
        "use_case": "_TestBackgroundMutation",
    }


def test_a_readonly_use_case_names_itself_and_keeps_the_requests_trace() -> None:
    use_case = _TestReadonly(
        MagicMock(), MagicMock(), MagicMock(), MagicMock(), AsyncMock()
    )
    use_case.seen = _Seen()

    with bind_log_context(trace_id="the-requests-trace"):
        asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context == {
        "trace_id": "the-requests-trace",
        "use_case": "_TestReadonly",
    }


def test_a_mutation_for_a_user_logs_under_the_user_and_its_tags() -> None:
    use_case = _TestMutation(*_mutation_deps())
    use_case.seen = _Seen()
    use_case.identity = _IDENTITY

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context["user_id"] == "7"
    assert use_case.seen.context["tenant_id"] == "9"
    assert current_log_context() == {}


def test_a_readonly_use_case_for_a_user_logs_under_the_user_and_its_tags() -> None:
    use_case = _TestReadonly(
        MagicMock(), MagicMock(), MagicMock(), MagicMock(), AsyncMock()
    )
    use_case.seen = _Seen()
    use_case.identity = _IDENTITY

    asyncio.run(use_case.execute(MagicMock(), MagicMock()))

    assert use_case.seen.context["user_id"] == "7"
    assert use_case.seen.context["tenant_id"] == "9"
    assert current_log_context() == {}


def test_a_use_case_that_runs_for_no_user_names_none() -> None:
    """The system, a guest and a job are not users, and are not reported as one."""
    mutation = _TestMutation(*_mutation_deps())
    mutation.seen = _Seen()
    background = _TestBackgroundMutation(*_mutation_deps())
    background.seen = _Seen()

    asyncio.run(mutation.execute(MagicMock(), MagicMock()))
    asyncio.run(background.execute(MagicMock(), MagicMock()))

    for seen in (mutation.seen, background.seen):
        assert "user_id" not in seen.context
        assert "tenant_id" not in seen.context


# The use cases of every kind, as an app form builds them, and the gates they pass.


@dataclass(frozen=True)
class _PickyGlobalProperties(SampleGlobalProperties):
    """Global properties that allow only what is open everywhere."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        return only_for is None and excluded is None


@dataclass(frozen=True)
class _PickyComponentProperties(SampleComponentProperties):
    """A component that allows only what is open in every component."""

    def allows(
        self, only_for: list[EnumValue] | None, excluded: list[EnumValue] | None
    ) -> bool:
        return only_for is None and excluded is None


@dataclass(frozen=True)
class _PickyMutationContext(SampleLoggedInMutationContext):
    """A reader who may use no feature."""

    def allows(
        self, only_for: list[EnumValue | list[EnumValue]] | None
    ) -> EnumValue | None:
        return cast(EnumValue, only_for[0]) if only_for else None


@dataclass(frozen=True)
class _PickyReadonlyContext(SampleLoggedInReadonlyContext):
    """A reader who may look at no feature."""

    def allows(
        self, only_for: list[EnumValue | list[EnumValue]] | None
    ) -> EnumValue | None:
        return cast(EnumValue, only_for[0]) if only_for else None


class _PickyShelve(ShelveBookUseCase):
    async def _construct_context(
        self, auth_token: AuthToken, domain_context: DomainContext
    ) -> SampleLoggedInMutationContext:
        return _PickyMutationContext(
            auth_token=auth_token, domain_context=domain_context
        )


class _PickyCount(CountShelfUseCase):
    async def _construct_context(
        self, auth_token: AuthToken
    ) -> SampleLoggedInReadonlyContext:
        return _PickyReadonlyContext(auth_token=auth_token)


@mutation_use_case(Genre.FICTION)
class _ShelveFiction(_PickyShelve):
    """Only for those who may shelve fiction."""


@mutation_use_case(only_for_component=[Genre.FICTION])
class _ShelveInOneComponent(_PickyShelve):
    """Only in one component."""


@mutation_use_case(exclude_globally=[Genre.FICTION])
class _ShelveNotEverywhere(_PickyShelve):
    """Not everywhere."""


@readonly_use_case(Genre.FICTION)
class _CountFiction(_PickyCount):
    """Only for those who may look at fiction."""


@readonly_use_case(exclude_component=[Genre.FICTION])
class _CountNotInOneComponent(_PickyCount):
    """Not in one component."""


@readonly_use_case(only_for_globally=[Genre.FICTION])
class _CountSomewhere(_PickyCount):
    """Only somewhere."""


@guest_mutation_use_case(only_for_globally=[Genre.FICTION])
class _SignSomewhere(SignGuestbookUseCase):
    """Only somewhere."""


@guest_readonly_use_case(exclude_globally=[Genre.FICTION])
class _GreetNotEverywhere(GreetGuestUseCase):
    """Not everywhere."""


_STAMPER = AuthTokenStamper(SAMPLE_AUTH_TOKEN_SECRET, TimeProvider())
_SHELVE_ARGS = ShelveBookArgs(
    name=BookName("Dune"), genre=Genre.FICTION, isbn=None, pages=412, keywords=[]
)
_COUNT_ARGS = CountShelfArgs(genre=None, genres=[], include_lent=False)


def _codecs() -> ModuleExplorerRealmCodecRegistry:
    return ModuleExplorerRealmCodecRegistry.build_from_module_root(sample, sample_app)


def _mutation(  # type: ignore[explicit-any]
    cls: type[Any],
    ports: Any = None,
    recorder: MutationInvocationRecorder | None = None,
) -> Any:
    return cls(
        ports or SampleAppPorts(SampleLedger()),
        _PickyGlobalProperties(),
        FixedTimeProvider(),
        _codecs(),
        MagicMock(),
        recorder or KeptMutationInvocationRecorder(),
        WebsocketProgressReporterFactory(),
        _STAMPER,
    )


def _readonly(cls: type[Any], ports: Any = None) -> Any:  # type: ignore[explicit-any]
    return cls(
        ports or SampleAppPorts(SampleLedger()),
        _PickyGlobalProperties(),
        FixedTimeProvider(),
        _codecs(),
        MagicMock(),
        KeptMutationInvocationRecorder(),
        _STAMPER,
    )


def _logged_in(component: SampleComponentProperties | None = None) -> LoggedInSession:
    return LoggedInSession(
        component_properties=component or SampleComponentProperties(),
        trace_id=TraceId.new(),
        auth_token_ext=_STAMPER.stamp_for_general_long(EntityId("7")).to_ext(),
    )


def _guest(auth_token_ext: AuthTokenExt | None = None) -> GuestSession:
    return GuestSession(
        component_properties=SampleComponentProperties(),
        trace_id=TraceId.new(),
        auth_token_ext=auth_token_ext,
    )


def test_an_empty_context_allows_everything() -> None:
    assert EmptyContext().allows([Genre.FICTION]) is None


def test_the_scoping_decorators_say_where_a_use_case_runs() -> None:
    assert _ShelveFiction.get_only_for_use_case_context() == [Genre.FICTION]
    assert _ShelveInOneComponent.get_only_for_component() == [Genre.FICTION]
    assert _ShelveNotEverywhere.get_excluded_globally() == [Genre.FICTION]
    assert _CountFiction.get_only_for_use_case_context() == [Genre.FICTION]
    assert _CountNotInOneComponent.get_excluded_component() == [Genre.FICTION]
    assert _CountSomewhere.get_only_for_globally() == [Genre.FICTION]
    assert _SignSomewhere.get_only_for_globally() == [Genre.FICTION]
    assert _GreetNotEverywhere.get_excluded_globally() == [Genre.FICTION]


def test_a_background_mutation_runs_hourly_unless_told_otherwise() -> None:
    assert BackgroundMutationUseCase.get_background_mutation_crontab() == "0 * * * *"


def test_a_logged_in_mutation_runs_for_the_reader() -> None:
    context, result = asyncio.run(
        _mutation(_PickyShelve).execute(_logged_in(), _SHELVE_ARGS)
    )

    assert context.as_str() == "reader:7"
    assert result.name == BookName("Dune")


@pytest.mark.parametrize(
    ("cls", "component", "error"),
    [
        (_ShelveNotEverywhere, None, UnavailableGloballyError),
        (
            _ShelveInOneComponent,
            _PickyComponentProperties(),
            UnavailableForComponentError,
        ),
        (_ShelveFiction, None, UnavailableForContextError),
    ],
)
def test_a_logged_in_mutation_is_refused_where_it_is_not_available(  # type: ignore[explicit-any]
    cls: type[Any],
    component: SampleComponentProperties | None,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        asyncio.run(_mutation(cls).execute(_logged_in(component), _SHELVE_ARGS))


@pytest.mark.parametrize(
    ("cls", "component", "error"),
    [
        (_CountSomewhere, None, UnavailableGloballyError),
        (
            _CountNotInOneComponent,
            _PickyComponentProperties(),
            UnavailableForComponentError,
        ),
        (_CountFiction, None, UnavailableForContextError),
    ],
)
def test_a_logged_in_query_is_refused_where_it_is_not_available(  # type: ignore[explicit-any]
    cls: type[Any],
    component: SampleComponentProperties | None,
    error: type[Exception],
) -> None:
    with pytest.raises(error):
        asyncio.run(_readonly(cls).execute(_logged_in(component), _COUNT_ARGS))


def test_a_guest_use_case_is_refused_where_it_is_not_available() -> None:
    with pytest.raises(UnavailableGloballyError):
        asyncio.run(
            _mutation(_SignSomewhere).execute(_guest(), SignGuestbookArgs(message="hi"))
        )
    with pytest.raises(UnavailableGloballyError):
        asyncio.run(_readonly(_GreetNotEverywhere).execute(_guest(), GreetGuestArgs()))


def test_a_guest_mutation_with_a_bad_token_runs_as_a_guest() -> None:
    ledger = SampleLedger()
    asyncio.run(
        _mutation(SignGuestbookUseCase, SampleAppPorts(ledger)).execute(
            _guest(AuthTokenExt("aaa.bbb.ccc")),
            SignGuestbookArgs(message="hi"),
        )
    )

    assert [call.context for call in ledger.calls] == ["guest"]


def test_a_bad_argument_is_not_recorded_as_a_failure() -> None:
    """It is the caller's mistake, and the use case did nothing."""
    ledger = SampleLedger()
    ledger.fail_next_with(InputValidationError("No such shelf"))
    recorder = KeptMutationInvocationRecorder()

    with pytest.raises(InputValidationError):
        asyncio.run(
            _mutation(_PickyShelve, SampleAppPorts(ledger), recorder).execute(
                _logged_in(), _SHELVE_ARGS
            )
        )

    assert recorder.records == []


class _BrokenRecorder(KeptMutationInvocationRecorder):
    async def record(self, invocation_record: MutationInvocationRecord) -> None:
        raise RuntimeError("The records are away")


def test_a_failure_that_cannot_be_recorded_is_logged_and_raised(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ledger = SampleLedger()
    ledger.fail_next_with(RuntimeError("The shelf fell"))

    with pytest.raises(RuntimeError, match="The shelf fell"):
        asyncio.run(
            _mutation(_PickyShelve, SampleAppPorts(ledger), _BrokenRecorder()).execute(
                _logged_in(), _SHELVE_ARGS
            )
        )

    assert "Error writing invocation record" in caplog.text


def test_a_background_mutation_records_no_bad_argument_and_logs_a_lost_record(
    caplog: pytest.LogCaptureFixture,
) -> None:
    ledger = SampleLedger()
    ledger.fail_next_with(InputValidationError("No such shelf"))
    ledger.fail_next_with(RuntimeError("The duster broke"))
    recorder = _BrokenRecorder()
    use_case = DustShelvesUseCase(
        SampleAppPorts(ledger),
        SampleGlobalProperties(),
        FixedTimeProvider(),
        _codecs(),
        MagicMock(),
        recorder,
        WebsocketProgressReporterFactory(),
    )

    with pytest.raises(InputValidationError):
        asyncio.run(use_case.execute(EmptySession(), DustShelvesArgs()))
    with pytest.raises(RuntimeError, match="The duster broke"):
        asyncio.run(use_case.execute(EmptySession(), DustShelvesArgs()))

    assert "Error writing invocation record" in caplog.text


@dataclass(frozen=True)
class _StoragePorts(DomainPorts):
    """Where the transactional use cases keep things."""


class _ShelveInATransaction(
    TransactionalLoggedInMutationUseCase[
        _StoragePorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        LoggedInSession,
        SampleLoggedInMutationContext,
        ShelveBookArgs,
        ShelveBookResult,
    ]
):
    seen: ClassVar[list[str]] = []

    async def _construct_context(
        self, auth_token: AuthToken, domain_context: DomainContext
    ) -> SampleLoggedInMutationContext:
        return SampleLoggedInMutationContext(
            auth_token=auth_token, domain_context=domain_context
        )

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: SampleLoggedInMutationContext,
        args: ShelveBookArgs,
    ) -> ShelveBookResult:
        self.seen.append(type(uow).__name__)
        return ShelveBookResult(ref_id=EntityId("1"), name=args.name, isbn=None)


class _CountInATransaction(
    TransactionalLoggedInReadOnlyUseCase[
        _StoragePorts,
        SampleGlobalProperties,
        SampleComponentProperties,
        LoggedInSession,
        SampleLoggedInReadonlyContext,
        CountShelfArgs,
        CountShelfResult,
    ]
):
    async def _construct_context(
        self, auth_token: AuthToken
    ) -> SampleLoggedInReadonlyContext:
        return SampleLoggedInReadonlyContext(auth_token=auth_token)

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: SampleLoggedInReadonlyContext,
        args: CountShelfArgs,
    ) -> CountShelfResult:
        return CountShelfResult(count=len(await uow.get_for(Library).find_all()))


async def test_the_transactional_use_cases_work_in_a_unit_of_work(
    sample_world: AnySampleWorld,
) -> None:
    ports = _StoragePorts(domain_storage_engine=sample_world.storage_engine)
    _ShelveInATransaction.seen = []
    await sample_world.new_shelf()

    _, shelved = await _mutation(_ShelveInATransaction, ports).execute(
        _logged_in(), _SHELVE_ARGS
    )
    _, counted = await _readonly(_CountInATransaction, ports).execute(
        _logged_in(), _COUNT_ARGS
    )

    assert shelved.name == BookName("Dune")
    assert len(_ShelveInATransaction.seen) == 1
    assert counted.count == 1

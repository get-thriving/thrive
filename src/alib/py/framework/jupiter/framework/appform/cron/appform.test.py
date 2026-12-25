"""Tests for the cron app form, on the sample app's background job."""

import asyncio
import logging
import os
import signal
import types
from dataclasses import dataclass, field

import pytest
import sentry_sdk.crons
from jupiter.framework.appform.cron.appform import Cron
from jupiter.framework.appform.cron.exception import CronExceptionHandler
from jupiter.framework.appform.cron.execution_mode import CronExecutionMode
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.mutation_inovcation.invocation_record import (
    MutationInvocationResult,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.testing import sample, sample_app
from jupiter.framework.testing.kept_invocation_recorder import (
    KeptMutationInvocationRecorder,
)
from jupiter.framework.testing.sample_app.dust_shelves import (
    DustShelvesArgs,
    DustShelvesUseCase,
)
from jupiter.framework.testing.sample_app.shelf_jammed_error import ShelfJammedError
from jupiter.framework.testing.sample_app_support import (
    SampleAppPorts,
    SampleCall,
    SampleLedger,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)
from jupiter.framework.time_provider import CronRunTimeProvider


class _ShelfNotFoundError(EntityNotFoundError):
    """A kind of not found the cron has no handler of its own for."""


class _ClosedDustShelvesUseCase(DustShelvesUseCase):
    """A job the global properties do not allow."""

    @property
    def is_allowed_globally(self) -> bool:
        """Never."""
        return False


@dataclass
class _CheckIns:
    """The check-ins the cron made with Sentry."""

    calls: list[dict[str, object]] = field(default_factory=list)

    def capture_checkin(self, **kwargs: object) -> str:
        self.calls.append(kwargs)
        return "check-in-1"


@dataclass(frozen=True)
class _SampleCron:
    cron: Cron  # type: ignore[type-arg]
    ledger: SampleLedger
    recorder: KeptMutationInvocationRecorder


@pytest.fixture()
def check_ins(monkeypatch: pytest.MonkeyPatch) -> _CheckIns:
    """Sentry, as far as the cron sees it."""
    check_ins = _CheckIns()
    monkeypatch.setattr(sentry_sdk.crons, "capture_checkin", check_ins.capture_checkin)
    return check_ins


def _cron(
    mode: CronExecutionMode = CronExecutionMode.START_RUN_STOP,
    use_case_type: type[DustShelvesUseCase] = DustShelvesUseCase,
    extra_roots: list[types.ModuleType] | None = None,
) -> _SampleCron:
    ledger = SampleLedger()
    recorder = KeptMutationInvocationRecorder()
    cron: Cron = Cron.build_from_module_root(  # type: ignore[type-arg]
        SampleAppPorts(ledger),
        SampleGlobalProperties(),
        SampleServiceProperties(),
        CronRunTimeProvider(),
        ModuleExplorerRealmCodecRegistry.build_from_module_root(sample, sample_app),
        ModuleExplorerConceptRegistry.build_from_module_root(sample),
        recorder,
        use_case_type,
        CronExceptionHandler,
        mode,
        sample_app,
        *(extra_roots or []),
    )
    return _SampleCron(cron, ledger, recorder)


async def test_run_once_runs_the_job_and_records_it(check_ins: _CheckIns) -> None:
    """The job runs once, and its run is in the record of mutations."""
    sample_cron = _cron()

    await sample_cron.cron.run([])

    assert sample_cron.ledger.calls == [
        SampleCall("DustShelvesUseCase", "job", DustShelvesArgs())
    ]
    [record] = sample_cron.recorder.records
    assert (record.name, record.context_str, record.result) == (
        "DustShelvesUseCase",
        "job",
        MutationInvocationResult.SUCCESS,
    )


async def test_a_run_checks_in_to_sentry_with_the_jobs_schedule(
    check_ins: _CheckIns,
) -> None:
    """A run says it started and that it went well, on the job's own monitor."""
    await _cron().cron.run([])

    started, finished = check_ins.calls
    assert started["monitor_slug"] == "dust-shelves"
    assert started["status"] == sentry_sdk.crons.MonitorStatus.IN_PROGRESS
    assert started["monitor_config"] == {
        "schedule": {"type": "crontab", "value": "*/5 * * * *"},
        "timezone": "UTC",
        "checkin_margin": 15,
        "max_runtime": 120,
    }
    assert finished["monitor_slug"] == "dust-shelves"
    assert finished["check_in_id"] == "check-in-1"
    assert finished["status"] == sentry_sdk.crons.MonitorStatus.OK
    assert isinstance(finished["duration"], float)


async def test_an_error_the_app_has_a_handler_for_is_handled_and_still_a_failure(
    check_ins: _CheckIns, caplog: pytest.LogCaptureFixture
) -> None:
    """The handler logs it, the process goes on, and Sentry hears the run failed."""
    sample_cron = _cron()
    sample_cron.ledger.fail_next_with(ShelfJammedError("shelf 3"))

    with caplog.at_level(logging.ERROR):
        await sample_cron.cron.run([])

    assert "Cron exception ShelfJammedError: shelf 3" in caplog.messages
    assert check_ins.calls[-1]["status"] == sentry_sdk.crons.MonitorStatus.ERROR
    [record] = sample_cron.recorder.records
    assert record.result == MutationInvocationResult.FAILURE


async def test_an_error_is_handled_by_the_handler_of_what_it_is_a_kind_of(
    check_ins: _CheckIns, caplog: pytest.LogCaptureFixture
) -> None:
    """A particular not found is answered by the handler of not found."""
    sample_cron = _cron()
    sample_cron.ledger.fail_next_with(_ShelfNotFoundError("shelf 9"))

    with caplog.at_level(logging.ERROR):
        await sample_cron.cron.run([])

    assert "Cron exception EntityNotFoundError: shelf 9" in caplog.messages
    assert check_ins.calls[-1]["status"] == sentry_sdk.crons.MonitorStatus.ERROR


async def test_an_error_nothing_handles_stops_the_run(check_ins: _CheckIns) -> None:
    """It comes out, after Sentry hears the run failed."""
    sample_cron = _cron()
    sample_cron.ledger.fail_next_with(KeyError("cloth"))

    with pytest.raises(KeyError, match="cloth"):
        await sample_cron.cron.run([])

    assert check_ins.calls[-1]["status"] == sentry_sdk.crons.MonitorStatus.ERROR


def test_a_job_the_global_properties_do_not_allow_is_refused() -> None:
    """A cron that could never run its job does not start."""
    with pytest.raises(Exception, match="_ClosedDustShelvesUseCase is not allowed"):
        _cron(use_case_type=_ClosedDustShelvesUseCase)


def test_the_cron_says_how_it_runs() -> None:
    """Once, or forever."""
    assert _cron(CronExecutionMode.RUN_FOREVER).cron.execution_mode == (
        CronExecutionMode.RUN_FOREVER
    )


async def test_run_forever_runs_the_job_at_once_on_sigusr1(
    check_ins: _CheckIns,
) -> None:
    """The job waits for its schedule, and a SIGUSR1 has it run now."""
    sample_cron = _cron(CronExecutionMode.RUN_FOREVER)
    running = asyncio.create_task(sample_cron.cron.run([]))
    await asyncio.sleep(0.05)
    assert sample_cron.ledger.calls == []

    os.kill(os.getpid(), signal.SIGUSR1)
    for _ in range(200):
        if sample_cron.ledger.calls:
            break
        await asyncio.sleep(0.01)
    running.cancel()
    with pytest.raises(asyncio.CancelledError):
        await running

    assert sample_cron.ledger.calls == [
        SampleCall("DustShelvesUseCase", "job", DustShelvesArgs())
    ]


class _OwnNotFoundCronHandler(
    CronExceptionHandler[
        SampleGlobalProperties, SampleServiceProperties, EntityNotFoundError
    ]
):
    """An app's own handler of what the cron already handles."""


def test_the_crons_own_handlers_are_kept_over_an_apps() -> None:
    """For what the cron already handles, the app's handler is passed over."""
    own_handlers = types.ModuleType("_own_handlers")
    _OwnNotFoundCronHandler.__module__ = own_handlers.__name__
    own_handlers._OwnNotFoundCronHandler = _OwnNotFoundCronHandler  # type: ignore[attr-defined]

    cron = _cron(extra_roots=[own_handlers]).cron

    assert not isinstance(
        cron._exception_handlers[EntityNotFoundError], _OwnNotFoundCronHandler
    )


def test_an_error_has_one_handler() -> None:
    with pytest.raises(Exception, match="already added"):
        _cron().cron._add_exception_handler(
            EntityNotFoundError, _OwnNotFoundCronHandler  # type: ignore[arg-type]
        )

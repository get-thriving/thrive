"""Tests for the command the cron app form runs its use case through."""

import pytest
from jupiter.framework.appform.cron.commands import CronMutationCommand
from jupiter.framework.concepts.standard import ModuleExplorerConceptRegistry
from jupiter.framework.progress_reporter.reporters.noop import (
    NoOpProgressReporterFactory,
)
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.testing import sample, sample_app
from jupiter.framework.testing.fixed_time_provider import FixedTimeProvider
from jupiter.framework.testing.kept_invocation_recorder import (
    KeptMutationInvocationRecorder,
)
from jupiter.framework.testing.sample_app.dust_shelves import (
    DustShelvesArgs,
    DustShelvesUseCase,
)
from jupiter.framework.testing.sample_app_support import (
    SampleAppPorts,
    SampleCall,
    SampleLedger,
)
from jupiter.framework.testing.sample_properties import (
    SampleGlobalProperties,
    SampleServiceProperties,
)


def _dust_shelves(ledger: SampleLedger) -> DustShelvesUseCase:
    return DustShelvesUseCase(
        ports=SampleAppPorts(ledger),
        global_properties=SampleGlobalProperties(),
        time_provider=FixedTimeProvider(),
        realm_codec_registry=ModuleExplorerRealmCodecRegistry.build_from_module_root(
            sample, sample_app
        ),
        concept_registry=ModuleExplorerConceptRegistry.build_from_module_root(sample),
        invocation_recorder=KeptMutationInvocationRecorder(),
        progress_reporter_factory=NoOpProgressReporterFactory(),
    )


def _command(ledger: SampleLedger) -> CronMutationCommand:  # type: ignore[type-arg]
    use_case = _dust_shelves(ledger)
    return CronMutationCommand(
        SampleGlobalProperties(),
        SampleServiceProperties(),
        use_case._realm_codec_registry,
        use_case,
    )


async def test_the_use_case_runs_with_empty_arguments_of_its_own_kind() -> None:
    """A background mutation takes no input, so it gets its args with nothing in them."""
    ledger = SampleLedger()

    await _command(ledger).execute()

    assert ledger.calls == [SampleCall("DustShelvesUseCase", "job", DustShelvesArgs())]


async def test_what_the_use_case_raises_comes_out() -> None:
    """The command does not answer errors: the app form does."""
    ledger = SampleLedger()
    ledger.fail_next_with(ValueError("no dust cloth"))

    with pytest.raises(ValueError, match="no dust cloth"):
        await _command(ledger).execute()


async def test_a_subclass_of_a_use_case_runs_with_its_parents_arguments() -> None:
    """The args are read from the nearest base that names them."""

    class _DustHarder(DustShelvesUseCase):
        """Names no arguments of its own."""

    ledger = SampleLedger()
    use_case = _dust_shelves(ledger)
    use_case.__class__ = _DustHarder

    await CronMutationCommand(
        SampleGlobalProperties(),
        SampleServiceProperties(),
        use_case._realm_codec_registry,
        use_case,
    ).execute()

    assert ledger.calls == [SampleCall("_DustHarder", "job", DustShelvesArgs())]


def test_a_use_case_must_say_its_arguments() -> None:
    """In the type arguments of its base."""
    with pytest.raises(Exception, match="No args class found"):
        CronMutationCommand._infer_args_class(object())  # type: ignore[type-var]

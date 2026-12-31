"""Tests for how a cron process runs."""

from jupiter.framework.appform.cron.execution_mode import CronExecutionMode


def test_a_cron_runs_once_or_forever() -> None:
    """The two ways, by the names their configs use."""
    assert {m.value for m in CronExecutionMode} == {"start-run-stop", "run-forever"}

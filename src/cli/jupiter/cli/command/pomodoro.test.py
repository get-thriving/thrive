"""Tests for the command that times a pomodoro."""

import asyncio
from argparse import Namespace
from pathlib import Path

import beepy
import pytest
from jupiter.cli.command.pomodoro import Pomodoro
from jupiter.cli.testing.commands import a_command, logged_in
from jupiter.core.testing.world import World, realm_codec_registry
from jupiter.framework.appform.cli.session_storage import SessionStorage
from rich.console import Console


async def test_counts_down_twenty_five_minutes_then_beeps(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A second at a time, and the beep at the end."""
    slept: list[float] = []
    beeped: list[int] = []

    async def _sleep(seconds: float) -> None:
        slept.append(seconds)

    monkeypatch.setattr(asyncio, "sleep", _sleep)
    monkeypatch.setattr(beepy, "beep", beeped.append)
    session_path = logged_in(world, tmp_path)
    session_info = SessionStorage(session_path, realm_codec_registry()).load()

    with (tmp_path / "shown.txt").open("w") as shown:
        await a_command(world, Pomodoro, session_path)._run(
            Console(file=shown), session_info, Namespace()
        )

    assert slept == [1] * 25 * 60
    assert beeped == [6]

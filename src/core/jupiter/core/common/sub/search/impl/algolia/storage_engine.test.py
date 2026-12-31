"""Tests for the Algolia search storage engine."""

import asyncio
from types import SimpleNamespace
from typing import cast

import pytest
from aiohttp import ClientSession
from jupiter.core.common.sub.search.impl.algolia.index_name import (
    algolia_entities_index_name,
)
from jupiter.core.common.sub.search.impl.algolia.repository import (
    AlgoliaSearchRepository,
)
from jupiter.core.common.sub.search.impl.algolia.storage_engine import (
    AlgoliaSearchStorageEngine,
    AlgoliaSearchStorageEngineConfig,
    AlgoliaSearchUnitOfWork,
)
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.universe import Universe
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry


def test_close_closes_the_http_session() -> None:
    """A session left open is logged as an error, which is an issue in Sentry."""

    async def run() -> None:
        engine = AlgoliaSearchStorageEngine(
            ModuleExplorerRealmCodecRegistry.build_from_module_root(),
            AlgoliaSearchStorageEngineConfig(
                app_id="app",
                write_api_key="key",
                universe=Universe("thrive"),
                env=Env.LOCAL,
                instance=Instance("test"),
            ),
        )
        session = ClientSession()
        # What the client opens on its first request.
        engine._client._transporter._session = session

        await engine.close()

        assert session.closed

    asyncio.run(run())


def test_close_is_fine_when_nothing_was_searched() -> None:
    """Most runs of a job never open a session."""

    async def run() -> None:
        engine = AlgoliaSearchStorageEngine(
            ModuleExplorerRealmCodecRegistry.build_from_module_root(),
            AlgoliaSearchStorageEngineConfig(
                app_id="app",
                write_api_key="key",
                universe=Universe("thrive"),
                env=Env.LOCAL,
                instance=Instance("test"),
            ),
        )
        await engine.close()

    asyncio.run(run())


class _FakeClient:
    def __init__(self) -> None:
        self.calls: list[tuple[str, object]] = []

    async def set_settings(self, index: str, settings: object) -> SimpleNamespace:
        self.calls.append(("set_settings", index))
        return SimpleNamespace(task_id=7)

    async def wait_for_task(self, index: str, task_id: int) -> None:
        self.calls.append(("wait_for_task", task_id))


def test_the_index_settings_are_applied_before_the_first_unit_of_work(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Once: the same as Terraform's."""

    async def run() -> None:
        engine = AlgoliaSearchStorageEngine(
            ModuleExplorerRealmCodecRegistry.build_from_module_root(),
            AlgoliaSearchStorageEngineConfig(
                app_id="app",
                write_api_key="key",
                universe=Universe("thrive"),
                env=Env.LOCAL,
                instance=Instance("test"),
            ),
        )
        fake = _FakeClient()
        monkeypatch.setattr(engine, "_client", fake)

        async with engine.get_unit_of_work() as uow:
            with cast(AlgoliaSearchUnitOfWork, uow) as entered:
                assert entered is uow
            assert isinstance(uow.search_repository, AlgoliaSearchRepository)
        async with engine.get_unit_of_work():
            pass

        index = algolia_entities_index_name(Universe("thrive"), Env.LOCAL)
        assert fake.calls == [("set_settings", index), ("wait_for_task", 7)]

    asyncio.run(run())

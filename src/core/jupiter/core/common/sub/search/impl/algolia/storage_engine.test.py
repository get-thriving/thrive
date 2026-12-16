"""Tests for the Algolia search storage engine."""

import asyncio

from aiohttp import ClientSession
from jupiter.core.common.sub.search.impl.algolia.storage_engine import (
    AlgoliaSearchStorageEngine,
    AlgoliaSearchStorageEngineConfig,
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

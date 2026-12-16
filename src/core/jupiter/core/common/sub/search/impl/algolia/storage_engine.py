"""Algolia-backed search storage engine."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from types import TracebackType
from typing import Final

from algoliasearch.search.client import SearchClient
from jupiter.core.common.sub.search.impl.algolia.index_name import (
    algolia_entities_index_name,
)
from jupiter.core.common.sub.search.impl.algolia.index_settings import (
    ALGOLIA_ENTITIES_INDEX_SETTINGS,
)
from jupiter.core.common.sub.search.impl.algolia.repository import (
    AlgoliaSearchRepository,
)
from jupiter.core.common.sub.search.repository import SearchRepository
from jupiter.core.common.sub.search.storage_engine import (
    SearchStorageEngine,
    SearchUnitOfWork,
)
from jupiter.core.env import Env
from jupiter.core.instance import Instance
from jupiter.core.universe import Universe
from jupiter.framework.realm.realm import RealmCodecRegistry


class AlgoliaSearchUnitOfWork(SearchUnitOfWork):
    """An Algolia-specific search unit of work."""

    _search_repository: Final[AlgoliaSearchRepository]

    def __init__(self, search_repository: AlgoliaSearchRepository) -> None:
        """Constructor."""
        self._search_repository = search_repository

    def __enter__(self) -> "AlgoliaSearchUnitOfWork":
        """Enter the context."""
        return self

    def __exit__(
        self,
        _exc_type: type[BaseException] | None,
        _exc_val: BaseException | None,
        _exc_tb: TracebackType | None,
    ) -> None:
        """Exit context."""

    @property
    def search_repository(self) -> SearchRepository:
        """The search repository."""
        return self._search_repository


@dataclass(frozen=True)
class AlgoliaSearchStorageEngineConfig:
    """Credentials and placement for Algolia entity search.

    ``write_api_key`` must be an API key with indexing (write) permission for the
    target index, not the search-only key.

    ``universe`` and ``env`` select the index name via ``algolia_entities_index_name``
    (same rule as ``infra/terraform.tf``). Callers will typically take these from
    global properties.

    ``instance`` identifies the running deployment for record filtering (see the
    Algolia repository); callers will typically use ``global_properties.instance``.
    """

    app_id: str
    write_api_key: str
    universe: Universe
    env: Env
    instance: Instance


class AlgoliaSearchStorageEngine(SearchStorageEngine):
    """An Algolia-specific search engine."""

    _realm_codec_registry: Final[RealmCodecRegistry]
    _config: Final[AlgoliaSearchStorageEngineConfig]
    _client: Final[SearchClient]
    _index_name: Final[str]
    _settings_applied: bool

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        config: AlgoliaSearchStorageEngineConfig,
    ) -> None:
        """Constructor."""
        self._realm_codec_registry = realm_codec_registry
        self._config = config
        self._client = SearchClient(config.app_id, config.write_api_key)
        self._index_name = algolia_entities_index_name(config.universe, config.env)
        self._settings_applied = False

    async def initialize(self) -> None:
        """Apply canonical index settings (same schema as Terraform)."""
        response = await self._client.set_settings(
            self._index_name, ALGOLIA_ENTITIES_INDEX_SETTINGS
        )
        await self._client.wait_for_task(self._index_name, response.task_id)
        self._settings_applied = True

    @asynccontextmanager
    async def get_unit_of_work(self) -> AsyncIterator[SearchUnitOfWork]:
        """Get the unit of work."""
        if not self._settings_applied:
            await self.initialize()
        search_repository = AlgoliaSearchRepository(
            self._realm_codec_registry,
            self._client,
            self._index_name,
            self._config.instance,
        )
        yield AlgoliaSearchUnitOfWork(search_repository=search_repository)

    async def close(self) -> None:
        """Close the client's HTTP session, which aiohttp reports as leaked if left."""
        await self._client.close()

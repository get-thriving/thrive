"""Tests for the NoOp location resolver."""

import asyncio

from jupiter.core.common.sub.locations.resolver.impl.noop import NoOpLocationResolver
from jupiter.core.common.sub.search.limit import SearchLimit
from jupiter.core.common.sub.search.query import SearchQuery


def test_resolve_returns_no_candidates() -> None:
    resolver = NoOpLocationResolver()
    page = asyncio.run(resolver.resolve(SearchQuery("paris"), SearchLimit(5)))
    assert page.candidates == []

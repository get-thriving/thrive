"""Tests for the removal hooks."""

import inspect

import pytest
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import Entity
from jupiter.framework.storage.removal_hook import RemovalHook
from jupiter.framework.storage.repository import DomainUnitOfWork


def test_a_removal_hook_has_to_say_what_it_does() -> None:
    """The bare hook is abstract, and cannot be built."""
    assert inspect.isabstract(RemovalHook)
    with pytest.raises(TypeError):
        RemovalHook()  # type: ignore[abstract]


async def test_a_concrete_hook_is_called_with_what_was_removed() -> None:
    """The context, the unit of work and the entity, as given."""
    heard: list[object] = []

    class _Hook(RemovalHook):
        async def entity_removed(
            self, ctx: DomainContext, uow: DomainUnitOfWork, entity: Entity
        ) -> None:
            heard.extend([ctx, uow, entity])

    ctx, uow, entity = object(), object(), object()
    await _Hook().entity_removed(ctx, uow, entity)  # type: ignore[arg-type]

    assert heard == [ctx, uow, entity]

"""Remove the entities nested in an entity of their own type first.

An entity type that nests in itself (see `CrownEntity.nested_under`) keeps the
id of the one it is in, often with a foreign key to it, while its parent holds
all of them in one flat list. Removers must then go deepest first, so that no
row is deleted while others still point at it.
"""

from collections.abc import Awaitable, Callable
from typing import cast

from jupiter.framework.entity import CrownEntity
from jupiter.framework.storage.repository import CrownEntityRepository, DomainUnitOfWork


async def remove_nested_first(
    uow: DomainUnitOfWork,
    entity: CrownEntity,
    recurse: Callable[[CrownEntity], Awaitable[None]],
) -> None:
    """Hand each entity nested directly in this one to `recurse`, archived or not.

    It does nothing for an entity of a type that does not nest in itself.
    """
    nested_under = type(entity).nested_under()
    if nested_under is None:
        return
    repo = cast(CrownEntityRepository[CrownEntity], uow.get_for(type(entity)))
    nested = await repo.find_all_generic(
        parent_ref_id=entity.parent_ref_id,
        allow_archived=True,
        **{nested_under: [entity.ref_id]},
    )
    for child in nested:
        await recurse(child)

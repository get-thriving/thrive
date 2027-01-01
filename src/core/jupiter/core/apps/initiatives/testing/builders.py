"""Builders for initiatives, in a `World`."""

from typing import Any

from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.root import Initiative
from jupiter.core.apps.initiatives.use_case.create import (
    InitiativeCreateArgs,
    InitiativeCreateUseCase,
)
from jupiter.core.apps.initiatives.use_case.update import (
    InitiativeUpdateArgs,
    InitiativeUpdateUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.update_action import UpdateAction


async def an_initiative(
    world: World,
    name: str = "Have health as a focus",
    *,
    as_user: EntityId | None = None,
    **overrides: Any,
) -> Initiative:
    """A new initiative of a user, for all of 2027 unless asked."""
    fields: dict[str, Any] = {
        "name": InitiativeName(name),
        "is_key": False,
        "start_date": InitiativeDate("2027-Q1"),
        "end_date": InitiativeDate("2027-12"),
        "aspect_ref_id": None,
        "chapter_ref_id": None,
        "goal_ref_id": None,
    }
    fields.update(overrides)
    result = await world.execute(
        InitiativeCreateUseCase, InitiativeCreateArgs(**fields), as_user=as_user
    )
    return result.new_initiative


async def change_initiative(
    world: World,
    initiative: Initiative,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> Initiative:
    """Change only the fields named, as the WebUI does."""
    fields: dict[str, UpdateAction[Any]] = {
        "name": UpdateAction.do_nothing(),
        "status": UpdateAction.do_nothing(),
        "aspect_ref_id": UpdateAction.do_nothing(),
        "chapter_ref_id": UpdateAction.do_nothing(),
        "goal_ref_id": UpdateAction.do_nothing(),
        "is_key": UpdateAction.do_nothing(),
        "start_date": UpdateAction.do_nothing(),
        "end_date": UpdateAction.do_nothing(),
    }
    fields.update(
        {field: UpdateAction.change_to(value) for field, value in changes.items()}
    )
    result = await world.execute(
        InitiativeUpdateUseCase,
        InitiativeUpdateArgs(ref_id=initiative.ref_id, **fields),
        as_user=as_user,
    )
    return result.updated_initiative


def initiative_link(initiative: Initiative) -> EntityLink:
    """The link to an initiative, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.INITIATIVE.value, initiative.ref_id)

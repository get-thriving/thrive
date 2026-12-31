"""Tests for loading the aspects and goals of a life plan in tree order."""

from jupiter.core.apps.life_plan.service.load_top_level import LoadLifePlanTreeService
from jupiter.core.apps.life_plan.sub.aspects.use_case.archive import (
    AspectArchiveArgs,
    AspectArchiveUseCase,
)
from jupiter.core.apps.life_plan.sub.aspects.use_case.reoder_children import (
    AspectReorderChildrenArgs,
    AspectReorderChildrenUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World


async def _names(world: World) -> list[str]:
    workspace = await world.workspace()
    async with world.uow() as uow:
        tree = await LoadLifePlanTreeService().do_it(uow, workspace=workspace)
    return [str(node.name) for node in tree.nodes]


async def test_each_aspect_comes_with_its_goals_then_its_children(
    world: World,
) -> None:
    """Goals by name, each followed by its own; aspects in their stored order."""
    root = await the_root_aspect(world)
    work = await an_aspect(world, "Work")
    health = await an_aspect(world, "Health")
    sleep = await an_aspect(world, "Sleep", parent=health)
    marathon = await a_goal(world, health, "Run a marathon")
    await a_goal(world, health, "Run 10k", parent=marathon)
    await a_goal(world, health, "Eat well")
    await a_goal(world, sleep, "Sleep eight hours")
    await a_goal(world, work, "Get promoted")
    await world.execute(
        AspectReorderChildrenUseCase,
        AspectReorderChildrenArgs(
            ref_id=root.ref_id,
            new_order_of_child_aspects=[health.ref_id, work.ref_id],
        ),
    )

    assert await _names(world) == [
        "Health",
        "Eat well",
        "Run a marathon",
        "Run 10k",
        "Sleep",
        "Sleep eight hours",
        "Work",
        "Get promoted",
    ]


async def test_the_tree_has_lookups_and_no_archived_aspects(world: World) -> None:
    """By ref id, of all that are live."""
    health = await an_aspect(world, "Health")
    work = await an_aspect(world, "Work")
    marathon = await a_goal(world, health, "Run a marathon")
    await world.execute(AspectArchiveUseCase, AspectArchiveArgs(ref_id=work.ref_id))
    workspace = await world.workspace()

    async with world.uow() as uow:
        tree = await LoadLifePlanTreeService().do_it(uow, workspace=workspace)

    assert [str(node.name) for node in tree.nodes] == ["Health", "Run a marathon"]
    assert tree.aspects_by_ref_id[health.ref_id].ref_id == health.ref_id
    assert work.ref_id not in tree.aspects_by_ref_id
    assert tree.goals_by_ref_id[marathon.ref_id].ref_id == marathon.ref_id


async def test_without_life_plans_the_tree_is_empty(world: World) -> None:
    """Nothing is loaded."""
    health = await an_aspect(world, "Health")
    await a_goal(world, health, "Run a marathon")
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)
    workspace = await world.workspace()

    async with world.uow() as uow:
        tree = await LoadLifePlanTreeService().do_it(uow, workspace=workspace)

    assert tree.nodes == ()
    assert tree.aspects_by_ref_id == {}
    assert tree.goals_by_ref_id == {}

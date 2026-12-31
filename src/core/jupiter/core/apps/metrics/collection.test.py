"""Tests for the metrics of a workspace."""

from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_workspace() -> None:
    """It holds the metrics of one workspace."""
    collection = MetricCollection.new_metric_collection(
        make_domain_context(), EntityId("3")
    )

    assert collection.workspace.ref_id == EntityId("3")


async def test_each_workspace_has_one_holding_its_metrics(world: World) -> None:
    """It is made with the workspace, and metrics go in it."""
    metric = await a_metric(world)

    async with world.uow() as uow:
        collection = await uow.get_for(MetricCollection).load_by_parent(
            world.workspace_ref_id
        )
        metrics = await uow.get_for(Metric).find_all(collection.ref_id)

    assert [found.ref_id for found in metrics] == [metric.ref_id]

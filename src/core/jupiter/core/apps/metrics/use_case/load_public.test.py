"""Tests for loading a published metric, as anyone."""

import pytest
from jupiter.core.apps.metrics.testing.builders import (
    a_metric,
    an_entry,
    metric_entry_link,
    metric_link,
)
from jupiter.core.apps.metrics.use_case.archive import (
    MetricArchiveArgs,
    MetricArchiveUseCase,
)
from jupiter.core.apps.metrics.use_case.load_public import (
    MetricLoadPublicArgs,
    MetricLoadPublicUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _a_published_metric(world: World) -> PublishEntity:
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    entry = await an_entry(world, metric.ref_id)
    await dress_up(world, metric_entry_link(entry), location=False)
    return await publish_entity(world, metric_link(metric), activate=True)


async def test_a_published_metric_is_loaded_by_anyone(world: World) -> None:
    """With its entries' contacts by default, but no tasks or publishing."""
    published = await _a_published_metric(world)

    result = await world.execute(
        MetricLoadPublicUseCase,
        MetricLoadPublicArgs(
            external_id=published.external_id, include_entry_tags_and_contacts=None
        ),
        as_user=AS_GUEST,
    )

    assert result.metric.ref_id == published.owner.ref_id
    assert len(result.metric_entries) == 1
    assert result.metric_entry_contacts is not None
    assert result.collection_tasks == []
    assert result.publish_entity is None
    assert result.access_status is None


async def test_the_entries_contacts_can_be_left_out(world: World) -> None:
    """Asking for them not to come is heard."""
    published = await _a_published_metric(world)

    result = await world.execute(
        MetricLoadPublicUseCase,
        MetricLoadPublicArgs(
            external_id=published.external_id, include_entry_tags_and_contacts=False
        ),
        as_user=AS_GUEST,
    )

    assert result.metric_entry_contacts is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    metric = await a_metric(world)
    draft = await publish_entity(world, metric_link(metric))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            MetricLoadPublicUseCase,
            MetricLoadPublicArgs(
                external_id=draft.external_id, include_entry_tags_and_contacts=None
            ),
            as_user=AS_GUEST,
        )


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a metric."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a metric"):
        await world.execute(
            MetricLoadPublicUseCase,
            MetricLoadPublicArgs(
                external_id=published.external_id, include_entry_tags_and_contacts=None
            ),
            as_user=AS_GUEST,
        )


async def test_an_archived_metric_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    metric = await a_metric(world)
    published = await publish_entity(world, metric_link(metric), activate=True)
    await world.execute(MetricArchiveUseCase, MetricArchiveArgs(ref_id=metric.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            MetricLoadPublicUseCase,
            MetricLoadPublicArgs(
                external_id=published.external_id, include_entry_tags_and_contacts=None
            ),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return metric_link(await a_metric(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            MetricLoadPublicUseCase,
            MetricLoadPublicArgs(
                external_id=published.external_id,
                include_entry_tags_and_contacts=False,
            ),
            as_user=AS_GUEST,
        )

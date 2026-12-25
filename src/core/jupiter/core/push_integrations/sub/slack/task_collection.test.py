"""Tests for the collection of Slack tasks."""

from jupiter.core.push_integrations.sub.slack.task_collection import SlackTaskCollection
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId


def test_a_new_collection_belongs_to_its_group() -> None:
    """Of push integrations."""
    collection = SlackTaskCollection.new_slack_task_collection(
        make_domain_context(), push_integration_group_ref_id=EntityId("3")
    )

    assert collection.push_integration_group.ref_id == EntityId("3")

"""A Slack task which needs to be converted into an inbox task."""

from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.push_integrations.sub.slack.channel_name import SlackChannelName
from jupiter.core.push_integrations.sub.slack.user_name import SlackUserName
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    IsEntityLinkStd,
    LeafEntity,
    OwnsAtMostOne,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


@entity("SlackTaskCollection")
class SlackTask(LeafEntity):
    """A Slack task which needs to be converted into an inbox task."""

    slack_task_collection: ParentLink
    user: SlackUserName
    message: str
    generation_extra_info: PushGenerationExtraInfo
    has_generated_task: bool
    channel: SlackChannelName | None
    scheduling_params: SchedulingParams

    generated_task = OwnsAtMostOne(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.SLACK_TASK.value),
    )

    @staticmethod
    @create_entity_action
    def new_slack_task(
        ctx: DomainContext,
        slack_task_collection_ref_id: EntityId,
        user: SlackUserName,
        channel: SlackChannelName | None,
        message: str,
        generation_extra_info: PushGenerationExtraInfo,
        scheduling_params: SchedulingParams,
    ) -> "SlackTask":
        """Create a Slack task."""
        return SlackTask._create(
            ctx,
            name=SlackTask.build_name(user, channel),
            slack_task_collection=ParentLink(slack_task_collection_ref_id),
            user=user,
            channel=channel,
            message=message,
            generation_extra_info=generation_extra_info,
            scheduling_params=scheduling_params,
            has_generated_task=False,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        user: UpdateAction[SlackUserName],
        channel: UpdateAction[SlackChannelName | None],
        message: UpdateAction[str],
        generation_extra_info: UpdateAction[PushGenerationExtraInfo],
        scheduling_params: UpdateAction[SchedulingParams],
    ) -> "SlackTask":
        """Update slack task."""
        return self._new_version(
            ctx,
            user=user.or_else(self.user),
            channel=channel.or_else(self.channel),
            message=message.or_else(self.message),
            generation_extra_info=generation_extra_info.or_else(
                self.generation_extra_info,
            ),
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
        )

    @update_entity_action
    def mark_as_used_for_generation(
        self,
        ctx: DomainContext,
    ) -> "SlackTask":
        """Mark this task as used for generating an inbox task."""
        if self.has_generated_task:
            raise InputValidationError(
                f"Slack task id={self.ref_id} already has an inbox task generated for it",
            )
        return self._new_version(
            ctx,
            has_generated_task=True,
        )

    @staticmethod
    def build_name(user: SlackUserName, channel: SlackChannelName | None) -> EntityName:
        """Construct a name."""
        if channel is None:
            return EntityName(f"Respond to {user}'s DM")
        return EntityName(f"Respond to {user} on channel {channel}")

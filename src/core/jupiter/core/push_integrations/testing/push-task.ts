// The tasks that come in from email and Slack, as the WebAPI sends them
// (ADR 0027).
import type {
  EmailAddress,
  EmailTask,
  EmailUserName,
  EntityId,
  EntityName,
  PushGenerationExtraInfo,
  SlackChannelName,
  SlackTask,
  SlackUserName,
  Timestamp,
  Timezone,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, Schedulability } from "@jupiter/webapi-client";

const CREATED = "2026-06-01T09:00:00Z" as Timestamp;

/** What a task generated from a push says of itself: nothing but the basics. */
export function aGenerationExtraInfo(
  overrides: Partial<PushGenerationExtraInfo> = {},
): PushGenerationExtraInfo {
  return {
    timezone: "UTC" as Timezone,
    eisen: Eisen.REGULAR,
    difficulty: Difficulty.EASY,
    ...overrides,
  };
}

/** An email from Ann, about the quarterly report, its task not yet made. */
export function anEmailTask(
  refId: string,
  overrides: Partial<EmailTask> = {},
): EmailTask {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: `Email ${refId}` as EntityName,
    email_task_collection_ref_id: "1",
    from_address: "ann@example.com" as EmailAddress,
    from_name: "Ann" as EmailUserName,
    to_address: "me@example.com" as EmailAddress,
    subject: "The quarterly report",
    body: "Can you look at it?",
    generation_extra_info: aGenerationExtraInfo(),
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    has_generated_task: false,
    ...overrides,
  };
}

/** A Slack message from Ann on #general, its task not yet made. */
export function aSlackTask(
  refId: string,
  overrides: Partial<SlackTask> = {},
): SlackTask {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: `Slack ${refId}` as EntityName,
    slack_task_collection_ref_id: "1",
    user: "ann" as SlackUserName,
    message: "Can you look at the report?",
    channel: "general" as SlackChannelName,
    generation_extra_info: aGenerationExtraInfo(),
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    has_generated_task: false,
    ...overrides,
  };
}

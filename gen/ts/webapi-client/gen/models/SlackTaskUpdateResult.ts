/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InboxTask } from './InboxTask';
import type { SlackTask } from './SlackTask';
/**
 * SlackTaskUpdate result.
 */
export type SlackTaskUpdateResult = {
    updated_slack_task: SlackTask;
    updated_inbox_task?: (InboxTask | null);
};


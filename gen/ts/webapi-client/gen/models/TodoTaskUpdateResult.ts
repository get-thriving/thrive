/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { InboxTask } from './InboxTask';
import type { RecordScoreResult } from './RecordScoreResult';
import type { RecordStreakResult } from './RecordStreakResult';
import type { TodoTask } from './TodoTask';
/**
 * TodoTaskUpdate result.
 */
export type TodoTaskUpdateResult = {
    updated_todo_task: TodoTask;
    updated_inbox_task: InboxTask;
    record_score_result?: (RecordScoreResult | null);
    record_streak_result?: (RecordStreakResult | null);
};


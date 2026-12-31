/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ADate } from './ADate';
import type { ChoreName } from './ChoreName';
import type { ChoreSyncedState } from './ChoreSyncedState';
import type { EntityId } from './EntityId';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { SchedulingParams } from './SchedulingParams';
import type { Timestamp } from './Timestamp';
/**
 * A chore.
 */
export type Chore = {
    ref_id: EntityId;
    version: number;
    archived: boolean;
    archival_reason?: (string | null);
    created_time: Timestamp;
    last_modified_time: Timestamp;
    archived_time?: (Timestamp | null);
    name: ChoreName;
    chore_collection_ref_id: string;
    aspect_ref_id: EntityId;
    chapter_ref_id?: (EntityId | null);
    goal_ref_id?: (EntityId | null);
    stack_ref_id?: (EntityId | null);
    is_key: boolean;
    gen_params: RecurringTaskGenParams;
    scheduling_params: SchedulingParams;
    suspended: boolean;
    must_do: boolean;
    start_at_date: ADate;
    end_at_date?: (ADate | null);
    synced: ChoreSyncedState;
    sync_pending_since?: (Timestamp | null);
};


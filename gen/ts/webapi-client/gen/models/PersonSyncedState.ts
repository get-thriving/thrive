/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { ContactName } from './ContactName';
import type { RecurringTaskGenParams } from './RecurringTaskGenParams';
import type { Timestamp } from './Timestamp';
/**
 * The fields of a person that its tasks are made from, as last synced.
 *
 * Its name, which is its contact's and is on its catch up tasks and those of
 * its occasions, and its catch up params, whose absence means it has no
 * catch up tasks. Its scheduling params are not copied onto the tasks, so a
 * change to them leaves the person in sync.
 *
 */
export type PersonSyncedState = {
    name: ContactName;
    catch_up_params?: (RecurringTaskGenParams | null);
    synced_time: Timestamp;
};


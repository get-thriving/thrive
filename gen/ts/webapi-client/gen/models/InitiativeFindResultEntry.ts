/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccessStatus } from './AccessStatus';
import type { Aspect } from './Aspect';
import type { Chapter } from './Chapter';
import type { Contact } from './Contact';
import type { Goal } from './Goal';
import type { Initiative } from './Initiative';
import type { InitiativeMeasureEntry } from './InitiativeMeasureEntry';
import type { Location } from './Location';
import type { Note } from './Note';
import type { Tag } from './Tag';
import type { UserLight } from './UserLight';
/**
 * A single initiative, with what was asked for about it.
 */
export type InitiativeFindResultEntry = {
    initiative: Initiative;
    measures?: (Array<InitiativeMeasureEntry> | null);
    note?: (Note | null);
    aspect?: (Aspect | null);
    chapter?: (Chapter | null);
    goal?: (Goal | null);
    tags: Array<Tag>;
    contacts: Array<Contact>;
    location?: (Location | null);
    owner: UserLight;
    access_status: AccessStatus;
};


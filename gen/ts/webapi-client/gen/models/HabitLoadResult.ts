/* generated using openapi-typescript-codegen -- do not edit */
/* istanbul ignore file */
/* tslint:disable */
/* eslint-disable */
import type { AccessStatus } from './AccessStatus';
import type { ADate } from './ADate';
import type { Aspect } from './Aspect';
import type { Chapter } from './Chapter';
import type { Contact } from './Contact';
import type { Goal } from './Goal';
import type { Habit } from './Habit';
import type { HabitStack } from './HabitStack';
import type { HabitStreak } from './HabitStreak';
import type { HabitStreakInactivePeriod } from './HabitStreakInactivePeriod';
import type { HabitStreakMark } from './HabitStreakMark';
import type { InboxTask } from './InboxTask';
import type { Location } from './Location';
import type { Note } from './Note';
import type { PublishEntity } from './PublishEntity';
import type { Tag } from './Tag';
import type { TimeEventInDayBlock } from './TimeEventInDayBlock';
import type { UserLight } from './UserLight';
/**
 * HabitLoadResult.
 */
export type HabitLoadResult = {
    habit: Habit;
    stack?: (HabitStack | null);
    aspect: Aspect;
    chapter?: (Chapter | null);
    goal?: (Goal | null);
    inbox_tasks: Array<InboxTask>;
    inbox_tasks_total_cnt: number;
    inbox_tasks_page_size: number;
    streak: HabitStreak;
    streak_marks: Array<HabitStreakMark>;
    streak_mark_earliest_date: ADate;
    streak_mark_latest_date: ADate;
    streak_inactive_periods: Array<HabitStreakInactivePeriod>;
    tags: Array<Tag>;
    contacts: Array<Contact>;
    location?: (Location | null);
    note?: (Note | null);
    time_event_blocks: Array<TimeEventInDayBlock>;
    publish_entity?: (PublishEntity | null);
    owner: UserLight;
    access_status?: (AccessStatus | null);
};


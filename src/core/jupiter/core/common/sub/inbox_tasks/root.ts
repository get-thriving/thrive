import {
  AccessStatus,
  BigPlan,
  Chore,
  Contact,
  Difficulty,
  Eisen,
  EmailTask,
  Habit,
  HabitStack,
  ChoreStack,
  InboxTask,
  InboxTaskFindResultEntry,
  InboxTaskStatus,
  Location,
  Metric,
  Occasion,
  Person,
  RecurringTaskPeriod,
  SlackTask,
  TodoTask,
  UserLight,
} from "@jupiter/webapi-client";
import type { DateTime } from "luxon";

import { aDateToDate, compareADate } from "#/core/common/adate";
import {
  compareDifficulty,
  inferDurationMinsFromDifficulty,
} from "#/core/common/difficulty";
import { compareEisen } from "#/core/common/eisen";
import { compareIsKey } from "#/core/common/is-key";
import {
  BIG_PLAN,
  EMAIL_TASK,
  SLACK_TASK,
  TODO_TASK,
  parentLinkNamespaceFromEntityLinkWire,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";

// The difficulty of the tasks generated for owners that don't carry one of
// their own. Keep in step with inbox_tasks/root.py.
export const OCCASION_TASK_DIFFICULTY = Difficulty.EASY;
export const WORKING_MEM_CLEANUP_TASK_DIFFICULTY = Difficulty.EASY;

export interface InboxTaskOptimisticState {
  status: InboxTaskStatus;
  eisen?: Eisen;
}

export interface InboxTaskParent {
  bigPlan?: BigPlan;
  todoTask?: TodoTask;
  owner?: UserLight;
  accessStatus?: AccessStatus;
  /** When true, writes require current user to match ``owner`` (core lists). */
  writeRequiresOwner?: boolean;
  habit?: Habit;
  habitStack?: HabitStack;
  chore?: Chore;
  choreStack?: ChoreStack;
  metric?: Metric;
  person?: Person;
  contact?: Contact;
  occasion?: Occasion;
  slackTask?: SlackTask;
  emailTask?: EmailTask;
  location?: Location;
}

export function inboxTaskFindEntryToParent(
  entry: InboxTaskFindResultEntry,
): InboxTaskParent {
  return {
    bigPlan: entry.big_plan ?? undefined,
    todoTask: entry.todo_task ?? undefined,
    habit: entry.habit ?? undefined,
    habitStack: entry.habit_stack ?? undefined,
    chore: entry.chore ?? undefined,
    choreStack: entry.chore_stack ?? undefined,
    metric: entry.metric ?? undefined,
    person: entry.person ?? undefined,
    contact: entry.contact ?? undefined,
    occasion: entry.occasion ?? undefined,
    slackTask: entry.slack_task ?? undefined,
    emailTask: entry.email_task ?? undefined,
    owner: entry.owner ?? undefined,
    accessStatus: entry.access_status ?? undefined,
  };
}

interface InboxTaskFilterOptions {
  allowArchived?: boolean;
  allowSources?: string[];
  allowStatuses?: InboxTaskStatus[];
  allowEisens?: Eisen[];
  allowDifficulties?: Difficulty[];
  includeIfNoActionableDate?: boolean;
  actionableDateStart?: DateTime;
  actionableDateEnd?: DateTime;
  includeIfNoDueDate?: boolean;
  dueDateStart?: DateTime;
  dueDateEnd?: DateTime;
  allowPeriodsIfHabit?: RecurringTaskPeriod[];
  allowPeriodsIfChore?: RecurringTaskPeriod[];
  allowPeriodsForRecurringTasks?: RecurringTaskPeriod[];
}

export function filterInboxTasksForDisplay(
  inboxTasks: Array<InboxTask>,
  entriesByRefId: { [key: string]: InboxTaskParent },
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState },
  options: InboxTaskFilterOptions,
): Array<InboxTask> {
  return inboxTasks.filter((inboxTask) => {
    if (!options.allowArchived && inboxTask.archived) {
      return false;
    }

    if (options.allowSources !== undefined) {
      const pln = parentLinkNamespaceFromEntityLinkWire(inboxTask.owner);
      if (!options.allowSources.includes(pln)) {
        return false;
      }
    }

    if (options.allowStatuses !== undefined) {
      if (inboxTask.ref_id in optimisticUpdates) {
        if (
          !options.allowStatuses.includes(
            optimisticUpdates[inboxTask.ref_id].status,
          )
        ) {
          return false;
        }
      } else if (!options.allowStatuses.includes(inboxTask.status)) {
        return false;
      }
    }

    if (options.allowEisens !== undefined) {
      if (
        inboxTask.ref_id in optimisticUpdates &&
        optimisticUpdates[inboxTask.ref_id].eisen !== undefined
      ) {
        if (
          !options.allowEisens.includes(
            optimisticUpdates[inboxTask.ref_id].eisen as Eisen,
          )
        ) {
          return false;
        }
      } else if (!options.allowEisens.includes(inboxTask.eisen)) {
        return false;
      }
    }

    if (options.allowDifficulties !== undefined) {
      if (inboxTask.difficulty !== undefined && inboxTask.difficulty !== null) {
        if (!options.allowDifficulties.includes(inboxTask.difficulty)) {
          return false;
        }
      }
    }

    if (!options.includeIfNoActionableDate && !inboxTask.actionable_date) {
      return false;
    }

    if (options.actionableDateStart !== undefined) {
      if (
        inboxTask.actionable_date &&
        aDateToDate(inboxTask.actionable_date) < options.actionableDateStart
      ) {
        return false;
      }
    }

    if (options.actionableDateEnd !== undefined) {
      if (
        inboxTask.actionable_date &&
        aDateToDate(inboxTask.actionable_date) > options.actionableDateEnd
      ) {
        return false;
      }
    }

    if (!options.includeIfNoDueDate && !inboxTask.due_date) {
      return false;
    }

    if (options.dueDateStart !== undefined) {
      if (
        inboxTask.due_date &&
        aDateToDate(inboxTask.due_date) < options.dueDateStart
      ) {
        return false;
      }
    }

    if (options.dueDateEnd !== undefined) {
      if (
        inboxTask.due_date &&
        aDateToDate(inboxTask.due_date) > options.dueDateEnd
      ) {
        return false;
      }
    }

    if (options.allowPeriodsIfHabit) {
      // A task of no habit is not this filter's to keep out.
      const habit: Habit | undefined = entriesByRefId[inboxTask.ref_id]?.habit;
      if (
        habit &&
        !options.allowPeriodsIfHabit.includes(habit.gen_params.period)
      ) {
        return false;
      }
    }

    if (options.allowPeriodsIfChore) {
      const chore: Chore | undefined = entriesByRefId[inboxTask.ref_id]?.chore;
      if (
        chore &&
        !options.allowPeriodsIfChore.includes(chore.gen_params.period)
      ) {
        return false;
      }
    }

    // A task that does not recur, such as an email or Slack task's, is of
    // no period, and is not left out for one.
    if (options.allowPeriodsForRecurringTasks && inboxTask.recurring_timeline) {
      const inferredPeriod = inferPeriodForRecurringTask(
        inboxTask.recurring_timeline,
      );
      if (!options.allowPeriodsForRecurringTasks.includes(inferredPeriod)) {
        return false;
      }
    }

    return true;
  });
}

// SwiftView due-date stacks are nested (today ⊂ this week ⊂ this month, …).
// After filtering each stack, drop tasks already shown in a tighter one.
export function excludeInboxTasksAlreadyShown(
  inboxTasks: Array<InboxTask>,
  alreadyShown: Array<InboxTask>,
): Array<InboxTask> {
  if (alreadyShown.length === 0) {
    return inboxTasks;
  }

  const shownRefIds = new Set(
    alreadyShown.map((inboxTask) => inboxTask.ref_id),
  );
  return inboxTasks.filter((inboxTask) => !shownRefIds.has(inboxTask.ref_id));
}

interface InboxTaskSortOptions {
  dueDateAscending?: boolean;
}

export function sortInboxTasksNaturally(
  inboxTasks: Array<InboxTask>,
  options?: InboxTaskSortOptions,
): Array<InboxTask> {
  let cleanOptions: InboxTaskSortOptions = {
    dueDateAscending: true,
  };
  if (options !== undefined) {
    cleanOptions = options;
  }

  return [...inboxTasks].sort((i1, i2) => {
    if (i2.archived && !i1.archived) {
      return -1;
    }

    if (i1.archived && !i2.archived) {
      return 1;
    }

    return (
      (cleanOptions.dueDateAscending ? 1 : -1) *
        compareADate(i1.due_date, i2.due_date) ||
      compareIsKey(i1.is_key, i2.is_key) ||
      -1 * compareEisen(i1.eisen, i2.eisen) ||
      -1 * compareDifficulty(i1.difficulty, i2.difficulty)
    );
  });
}

export function sortInboxTasksByEisenAndDifficulty(
  inboxTasks: Array<InboxTask>,
  options?: InboxTaskSortOptions,
): Array<InboxTask> {
  let cleanOptions: InboxTaskSortOptions = {
    dueDateAscending: true,
  };
  if (options !== undefined) {
    cleanOptions = options;
  }

  return [...inboxTasks].sort((i1, i2) => {
    return (
      compareIsKey(i1.is_key, i2.is_key) ||
      -1 * compareEisen(i1.eisen, i2.eisen) ||
      -1 * compareDifficulty(i1.difficulty, i2.difficulty) ||
      (cleanOptions.dueDateAscending ? 1 : -1) *
        compareADate(i1.due_date, i2.due_date)
    );
  });
}

function compareHabitStackForInboxTaskSort(
  parent1: InboxTaskParent | undefined,
  parent2: InboxTaskParent | undefined,
): number {
  const stack1 = parent1?.habitStack ?? parent1?.choreStack;
  const stack2 = parent2?.habitStack ?? parent2?.choreStack;
  if (stack1 === undefined && stack2 === undefined) {
    return 0;
  }
  if (stack1 === undefined) {
    return 1;
  }
  if (stack2 === undefined) {
    return -1;
  }
  return (
    stack1.name.localeCompare(stack2.name) ||
    stack1.ref_id.localeCompare(stack2.ref_id)
  );
}

export function sortInboxTasksByHabitStackThenEisenAndDifficulty(
  inboxTasks: Array<InboxTask>,
  entriesByRefId: { [key: string]: InboxTaskParent },
  options?: InboxTaskSortOptions,
): Array<InboxTask> {
  let cleanOptions: InboxTaskSortOptions = {
    dueDateAscending: true,
  };
  if (options !== undefined) {
    cleanOptions = options;
  }

  return [...inboxTasks].sort((i1, i2) => {
    return (
      compareHabitStackForInboxTaskSort(
        entriesByRefId[i1.ref_id],
        entriesByRefId[i2.ref_id],
      ) ||
      compareIsKey(i1.is_key, i2.is_key) ||
      -1 * compareEisen(i1.eisen, i2.eisen) ||
      -1 * compareDifficulty(i1.difficulty, i2.difficulty) ||
      (cleanOptions.dueDateAscending ? 1 : -1) *
        compareADate(i1.due_date, i2.due_date)
    );
  });
}

export function isInboxTaskCoreFieldEditable(source: string): boolean {
  return (
    source === TODO_TASK ||
    source === BIG_PLAN ||
    source === SLACK_TASK ||
    source === EMAIL_TASK
  );
}

export function doesInboxTaskAllowChangingBigPlan(source: string): boolean {
  return source === TODO_TASK || source === BIG_PLAN;
}

function inferPeriodForRecurringTask(timeline: string): RecurringTaskPeriod {
  const parts = timeline.split(",");
  if (parts.length === 5) {
    return RecurringTaskPeriod.DAILY;
  } else if (parts.length === 4) {
    return RecurringTaskPeriod.WEEKLY;
  } else if (parts.length === 3) {
    return RecurringTaskPeriod.MONTHLY;
  } else if (parts.length === 2) {
    return RecurringTaskPeriod.QUARTERLY;
  } else if (parts.length === 1) {
    return RecurringTaskPeriod.YEARLY;
  } else {
    throw new Error(`Invalid timeline: ${timeline}`);
  }
}

export function inferDurationMinsFromInboxTask(inboxTask: InboxTask): number {
  return inferDurationMinsFromDifficulty(inboxTask.difficulty);
}

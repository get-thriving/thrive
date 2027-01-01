import { NamedEntityTag } from "@jupiter/webapi-client";

/** Where a named entity is in the workspace, and what it is called there. */
export interface WorkspaceEntityPlace {
  path: string;
  label: string;
}

/**
 * The page of a named entity, when it has one. An entity that lives under
 * another, as an occasion does under its person, has one only when the parent
 * is known.
 */
export function workspaceEntityPlace(
  entityTag: NamedEntityTag,
  refId: string,
  parentRefId?: string | null,
): WorkspaceEntityPlace | null {
  function at(path: string, label: string): WorkspaceEntityPlace {
    return { path, label };
  }

  switch (entityTag) {
    case NamedEntityTag.TODO_TASK:
      return at(`/app/workspace/apps/todos/${refId}`, "Todo Task");
    case NamedEntityTag.WORKING_MEM:
      return at(`/app/workspace/apps/working-mem`, "Working Mem");
    case NamedEntityTag.TIME_PLAN:
      return at(`/app/workspace/apps/time-plans/${refId}`, "Time Plan");
    case NamedEntityTag.TIME_PLAN_ACTIVITY:
      return at(
        `/app/workspace/apps/time-plans/no-parent/${refId}`,
        "Time Plan Activity",
      );
    case NamedEntityTag.SCHEDULE_STREAM:
      return at(
        `/app/workspace/calendar/schedule/stream/${refId}`,
        "Schedule Stream",
      );
    case NamedEntityTag.SCHEDULE_EXPORT:
      return at(
        `/app/workspace/calendar/schedule/export/${refId}`,
        "Schedule Export",
      );
    case NamedEntityTag.SCHEDULE_EVENT_IN_DAY:
      return at(
        `/app/workspace/calendar/schedule/event-in-day/${refId}`,
        "Schedule Event In Day",
      );
    case NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS:
      return at(
        `/app/workspace/calendar/schedule/event-full-days/${refId}`,
        "Schedule Event Full Days",
      );
    case NamedEntityTag.HABIT:
      return at(`/app/workspace/apps/habits/habits/${refId}`, "Habit");
    case NamedEntityTag.HABIT_STACK:
      return at(`/app/workspace/apps/habits/stacks/${refId}`, "Habit Stack");
    case NamedEntityTag.CHORE:
      return at(`/app/workspace/apps/chores/chores/${refId}`, "Chore");
    case NamedEntityTag.CHORE_STACK:
      return at(`/app/workspace/apps/chores/stacks/${refId}`, "Chore Stack");
    case NamedEntityTag.BIG_PLAN:
      return at(`/app/workspace/apps/big-plans/${refId}`, "Big Plan");
    case NamedEntityTag.BIG_PLAN_MILESTONE:
      return parentRefId
        ? at(
            `/app/workspace/apps/big-plans/${parentRefId}/milestones/${refId}`,
            "Big Plan Milestone",
          )
        : null;
    case NamedEntityTag.INITIATIVE:
      return at(`/app/workspace/apps/initiatives/${refId}`, "Initiative");
    case NamedEntityTag.JOURNAL:
      return at(`/app/workspace/apps/journals/${refId}`, "Journal");
    case NamedEntityTag.DIR:
      return at(`/app/workspace/apps/docs/${refId}`, "Folder");
    case NamedEntityTag.DOC:
      return at(`/app/workspace/apps/docs/no-parent/${refId}`, "Doc");
    case NamedEntityTag.VACATION:
      return at(`/app/workspace/apps/vacations/vacation/${refId}`, "Vacation");
    case NamedEntityTag.TRAVEL_WISH:
      return at(
        `/app/workspace/apps/vacations/wish-list/${refId}`,
        "Travel Wish",
      );
    case NamedEntityTag.ASPECT:
      return at(`/app/workspace/apps/life-plan/aspects/${refId}`, "Aspect");
    case NamedEntityTag.CHAPTER:
      return at(`/app/workspace/apps/life-plan/chapters/${refId}`, "Chapter");
    case NamedEntityTag.GOAL:
      return at(`/app/workspace/apps/life-plan/goals/${refId}`, "Goal");
    case NamedEntityTag.MILESTONE:
      return at(
        `/app/workspace/apps/life-plan/milestones/${refId}`,
        "Milestone",
      );
    case NamedEntityTag.VISION:
      return at(`/app/workspace/apps/life-plan/visions/${refId}`, "Vision");
    case NamedEntityTag.SMART_LIST:
      return at(`/app/workspace/apps/smart-lists/${refId}`, "Smart List");
    case NamedEntityTag.SMART_LIST_ITEM:
      return at(
        `/app/workspace/apps/smart-lists/no-parent/${refId}`,
        "Smart List Item",
      );
    case NamedEntityTag.METRIC:
      return at(`/app/workspace/apps/metrics/${refId}`, "Metric");
    case NamedEntityTag.METRIC_ENTRY:
      return at(
        `/app/workspace/apps/metrics/no-parent/${refId}`,
        "Metric Entry",
      );
    case NamedEntityTag.PERSON:
      return at(`/app/workspace/apps/prm/persons/${refId}`, "Person");
    case NamedEntityTag.OCCASION:
      return parentRefId
        ? at(
            `/app/workspace/apps/prm/persons/${parentRefId}/occasions/${refId}`,
            "Occasion",
          )
        : null;
    case NamedEntityTag.CIRCLE:
      return at(`/app/workspace/apps/prm/circles/${refId}`, "Circle");
    case NamedEntityTag.SLACK_TASK:
      return at(
        `/app/workspace/push-integrations/slack-tasks/${refId}`,
        "Slack Task",
      );
    case NamedEntityTag.EMAIL_TASK:
      return at(
        `/app/workspace/push-integrations/email-tasks/${refId}`,
        "Email Task",
      );
    default:
      return null;
  }
}

/** The workspace path of a named entity, when it has one. */
export function workspacePathForEntityTag(
  entityTag: NamedEntityTag,
  refId: string,
  parentRefId?: string | null,
): string | null {
  return workspaceEntityPlace(entityTag, refId, parentRefId)?.path ?? null;
}

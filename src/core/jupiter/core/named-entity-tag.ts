import { NamedEntityTag } from "@jupiter/webapi-client";

export function entityTagName(entityTag: NamedEntityTag): string {
  switch (entityTag) {
    case NamedEntityTag.OTHER:
      return "Other";
    case NamedEntityTag.TODO_TASK:
      return "Todo Task";
    case NamedEntityTag.HOME_TAB:
      return "Home Tab";
    case NamedEntityTag.HOME_WIDGET:
      return "Home Widget";
    case NamedEntityTag.WORKING_MEM:
      return "Working Mem";
    case NamedEntityTag.TIME_PLAN:
      return "Time Plan";
    case NamedEntityTag.TIME_PLAN_ACTIVITY:
      return "Time Plan Activity";
    case NamedEntityTag.SCHEDULE_STREAM:
      return "Schedule Stream";
    case NamedEntityTag.SCHEDULE_EXPORT:
      return "Schedule Export";
    case NamedEntityTag.SCHEDULE_EVENT_IN_DAY:
      return "Schedule Event In Day";
    case NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS:
      return "Schedule Event Full Days";
    case NamedEntityTag.HABIT:
      return "Habit";
    case NamedEntityTag.HABIT_STACK:
      return "Habit Stack";
    case NamedEntityTag.CHORE:
      return "Chore";
    case NamedEntityTag.CHORE_STACK:
      return "Chore Stack";
    case NamedEntityTag.BIG_PLAN:
      return "Big Plan";
    case NamedEntityTag.BIG_PLAN_MILESTONE:
      return "Big Plan Milestone";
    case NamedEntityTag.INITIATIVE:
      return "Initiative";
    case NamedEntityTag.JOURNAL:
      return "Journal";
    case NamedEntityTag.CHAPTER:
      return "Chapter";
    case NamedEntityTag.GOAL:
      return "Goal";
    case NamedEntityTag.MILESTONE:
      return "Milestone";
    case NamedEntityTag.VISION:
      return "Vision";
    case NamedEntityTag.DOC:
      return "Doc";
    case NamedEntityTag.DIR:
      return "Folder";
    case NamedEntityTag.VACATION:
      return "Vacation";
    case NamedEntityTag.TRAVEL_WISH:
      return "Travel Wish";
    case NamedEntityTag.ASPECT:
      return "Aspect";
    case NamedEntityTag.SMART_LIST:
      return "Smart List";
    case NamedEntityTag.SMART_LIST_ITEM:
      return "Smart List Item";
    case NamedEntityTag.METRIC:
      return "Metric";
    case NamedEntityTag.METRIC_ENTRY:
      return "Metric Entry";
    case NamedEntityTag.PERSON:
      return "Person";
    case NamedEntityTag.OCCASION:
      return "Occasion";
    case NamedEntityTag.CIRCLE:
      return "Circle";
    case NamedEntityTag.SLACK_TASK:
      return "Slack Task";
    case NamedEntityTag.EMAIL_TASK:
      return "Email Task";
  }
}

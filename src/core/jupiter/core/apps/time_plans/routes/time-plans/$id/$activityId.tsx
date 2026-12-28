import type {
  AccessStatus,
  AspectSummary,
  BigPlanSummary,
  ChapterSummary,
  Chore,
  ChoreStack,
  Contact,
  Habit,
  HabitStack,
  GoalSummary,
  InboxTask,
  LifePlan,
  MilestoneSummary,
  Tag,
  TimeEventInDayBlock,
  TimePlan,
  TimePlanActivity,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
  Note,
} from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  InboxTaskStatus,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import { FormControl, Stack } from "@mui/material";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  useNavigate,
  useNavigation,
  useParams,
  useRouteLoaderData,
  useSearchParams,
} from "react-router";
import { useContext, useMemo, useState } from "react";
import { z } from "zod";
import { parseParams } from "zodix";

import { TodoTaskInlineEditor } from "#/core/apps/todo/components/inline-editor";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import {
  sortInboxTaskTimeEventsNaturally,
  timeEventInDayBlockToTimezone,
} from "#/core/common/sub/time_events/time-event";
import { TIME_PLAN_ACTIVITY_TIME_EVENT_PARAM } from "#/core/apps/calendar/component/calendar-navigation";
import {
  sortInboxTasksNaturally,
  type InboxTaskParent,
} from "#/core/common/sub/inbox_tasks/root";
import { BigPlanInlineEditor } from "#/core/apps/big_plans/component/inline-editor";
import { HabitInlineEditor } from "#/core/apps/habits/component/inline-editor";
import { HabitStackInlineEditor } from "#/core/apps/habits/component/stack-inline-editor";
import { sortHabitsNaturally } from "#/core/apps/habits/root";
import { ChoreStackInlineEditor } from "#/core/apps/chores/component/stack-inline-editor";
import { sortChoresNaturally } from "#/core/apps/chores/root";
import { PeriodTag } from "#/core/common/component/period-tag";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { parseEntityLinkStd } from "#/core/common/entity-link";
import { entityLinkRefIdFromWire } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import {
  choreActivitiesForStackMembers,
  habitActivitiesForStackMembers,
} from "#/core/apps/time_plans/sub/activity/habit-chore-group";
import { ChoreInlineEditor } from "#/core/apps/chores/component/inline-editor";
import { InboxTaskInlineEditor } from "#/core/common/sub/inbox_tasks/component/inline-editor";
import { EntityPageLink } from "#/core/infra/component/entity-page-link";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { withTimePlanView } from "#/core/apps/time_plans/view-mode";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  NavMultipleSpread,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  TimeEventInDayBlockInlineEditor,
  timeEventInDayBlockLocation,
} from "#/core/common/sub/time_events/sub/in_day_block/component/inline-editor";
import { TimeEventInDayBlockStack } from "#/core/common/sub/time_events/sub/in_day_block/component/stack";
import { timePlanActivityTargetNameForEvent } from "#/core/apps/time_plans/sub/activity/root";
import { timePlanAllowsInboxTasks } from "#/core/apps/time_plans/root";
import { TimePlanActivityFeasabilitySelect } from "#/core/apps/time_plans/sub/activity/component/feasability-select";
import { TimePlanActivitKindSelect } from "#/core/apps/time_plans/sub/activity/component/kind-select";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { useTimePlanStore } from "#/core/apps/time_plans/store/context";
import { useTimePlanMutation } from "#/core/apps/time_plans/store/mutation";
import {
  ARCHIVE_TIME_PLAN_ACTIVITY,
  REMOVE_TIME_PLAN_ACTIVITY,
} from "#/core/apps/time_plans/store/mutations/archive-activity";
import {
  CREATE_NOTE,
  createdNoteKey,
} from "#/core/apps/time_plans/store/mutations/create-note";
import { ARCHIVE_TIME_EVENT } from "#/core/apps/time_plans/store/mutations/time-event";
import { UPDATE_INBOX_TASK_STATUS } from "#/core/apps/time_plans/store/mutations/update-inbox-task-status";
import { useRegen } from "#/core/apps/time_plans/store/regen-offer";
import type { IntentHandler } from "#/core/infra/component/intent-interceptor";
import {
  latestEntities,
  latestEntity,
  latestEntityOrNull,
  selectTimePlanView,
} from "#/core/apps/time_plans/store/view";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  type TopLevelInfo,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import { handleLoaderApiError } from "#/core/infra/errors.server";
import {
  ignoringTimePlanQueryChanges,
  TIME_PLAN_ACTIVITY_OWNED_PARAMS,
} from "#/core/apps/time_plans/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
  activityId: z.string(),
});

/** Where the rows of the activity itself save, each its one field. */
const UPDATE_ACTIVITY_ACTION =
  "/app/workspace/apps/time-plans/mutations/update-activity";

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Activity"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { activityId } = parseParams(params, ParamsSchema);

  try {
    // The time plan's own loader already has the summaries, tags, contacts and
    // the lists the editors pick from, plus the activity with its target; this
    // only gets what the panel adds on top.
    const result = await apiClient.timePlans.timePlanActivityLoadForPanel({
      ref_id: activityId,
      allow_archived: true,
    });

    return {
      timePlanActivity: result.time_plan_activity,
      targetInboxTask: result.target_inbox_task,
      targetInboxTaskInfo: result.target_inbox_task_info,
      targetBigPlan: result.target_big_plan,
      targetBigPlanInfo: result.target_big_plan_info,
      targetTodoTask: result.target_todo_task,
      targetTodoTaskInfo: result.target_todo_task_info,
      targetHabit: result.target_habit,
      targetHabitInfo: result.target_habit_info,
      targetHabitStack: result.target_habit_stack,
      targetHabitStackInfo: result.target_habit_stack_info,
      targetChore: result.target_chore,
      targetChoreInfo: result.target_chore_info,
      targetChoreStack: result.target_chore_stack,
      targetChoreStackInfo: result.target_chore_stack_info,
      stackInboxTasks: result.target_habit_stack
        ? result.stack_inbox_tasks
        : [],
      choreStackInboxTasks: result.target_chore_stack
        ? result.stack_inbox_tasks
        : [],
      activityTimeEventBlocks: result.time_event_blocks,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

// The loader keys off the activity id alone, so nothing that only moves
// through the query string - the view, the grouping, which event on the
// calendar opened this - is a reason to load the panel again. The time plan
// around it, and the list of plans around that, skip them the same way.
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringTimePlanQueryChanges(
    standardShouldRevalidate,
    TIME_PLAN_ACTIVITY_OWNED_PARAMS,
  );

export default function TimePlanActivity() {
  const { id, activityId } = useParams();
  const [query] = useSearchParams();
  const timePlanView = query;
  const rawLoaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const rawParentLoaderData = useRouteLoaderData<{
    timePlan: TimePlan;
    accessStatus: AccessStatus | null;
    activities: TimePlanActivity[];
    activityTimeEventBlocks: TimeEventInDayBlock[];
    lifePlan: LifePlan;
    allAspects?: AspectSummary[] | null;
    allChapters?: ChapterSummary[] | null;
    allGoals?: GoalSummary[] | null;
    allMilestones?: MilestoneSummary[] | null;
    allBigPlans?: BigPlanSummary[] | null;
    allTags: Tag[];
    allContacts: Contact[];
    allStacks: HabitStack[];
    allChoreStacks: ChoreStack[];
    allHabits: Habit[];
    allChores: Chore[];
  }>("apps/time-plans/$id")!;
  const { entities } = useTimePlanStore();
  const planView = useMemo(
    () => selectTimePlanView(entities, rawParentLoaderData.timePlan),
    [entities, rawParentLoaderData.timePlan],
  );
  // The entities come from the time plan store, so they reflect local edits.
  // The store might not hold them any more while the panel animates away, so
  // the loader's copies are the fallback.
  const parentLoaderData = {
    ...rawParentLoaderData,
    activities: planView.activities,
    activityTimeEventBlocks: planView.activityTimeEventBlocks,
  };
  const {
    targetBigPlanInfo,
    targetTodoTaskInfo,
    targetHabitInfo,
    targetHabitStackInfo,
    targetChoreInfo,
    targetChoreStackInfo,
  } = rawLoaderData;
  const loaderData = {
    ...rawLoaderData,
    lifePlan: rawParentLoaderData.lifePlan,
    allAspects: rawParentLoaderData.allAspects,
    allChapters: rawParentLoaderData.allChapters,
    allGoals: rawParentLoaderData.allGoals,
    allMilestones: rawParentLoaderData.allMilestones,
    allBigPlans: rawParentLoaderData.allBigPlans,
    allTags: rawParentLoaderData.allTags,
    allContacts: rawParentLoaderData.allContacts,
    allStacks: rawParentLoaderData.allStacks,
    allChoreStacks: rawParentLoaderData.allChoreStacks,
    allHabits: rawParentLoaderData.allHabits,
    allChores: rawParentLoaderData.allChores,
    timePlanActivity: latestEntity(
      entities.activities,
      rawLoaderData.timePlanActivity,
    ),
    targetInboxTask: latestEntityOrNull(
      entities.inboxTasks,
      rawLoaderData.targetInboxTask,
    ),
    targetBigPlan: latestEntityOrNull(
      entities.bigPlans,
      rawLoaderData.targetBigPlan,
    ),
    targetBigPlanInfo: targetBigPlanInfo && {
      ...targetBigPlanInfo,
      inbox_tasks: latestEntities(
        entities.inboxTasks,
        targetBigPlanInfo.inbox_tasks,
      ),
    },
    targetTodoTask: latestEntityOrNull(
      entities.todoTasks,
      rawLoaderData.targetTodoTask,
    ),
    targetTodoTaskInfo: targetTodoTaskInfo && {
      ...targetTodoTaskInfo,
      inbox_task: latestEntity(
        entities.inboxTasks,
        targetTodoTaskInfo.inbox_task,
      ),
    },
    targetHabit: latestEntityOrNull(entities.habits, rawLoaderData.targetHabit),
    targetHabitInfo: targetHabitInfo && {
      ...targetHabitInfo,
      stack: latestEntityOrNull(entities.habitStacks, targetHabitInfo.stack),
      inbox_tasks: latestEntities(
        entities.inboxTasks,
        targetHabitInfo.inbox_tasks,
      ),
    },
    targetHabitStack: latestEntityOrNull(
      entities.habitStacks,
      rawLoaderData.targetHabitStack,
    ),
    targetHabitStackInfo: targetHabitStackInfo && {
      ...targetHabitStackInfo,
      habits: latestEntities(entities.habits, targetHabitStackInfo.habits),
    },
    targetChore: latestEntityOrNull(entities.chores, rawLoaderData.targetChore),
    targetChoreInfo: targetChoreInfo && {
      ...targetChoreInfo,
      stack: latestEntityOrNull(entities.choreStacks, targetChoreInfo.stack),
      inbox_tasks: latestEntities(
        entities.inboxTasks,
        targetChoreInfo.inbox_tasks,
      ),
    },
    targetChoreStack: latestEntityOrNull(
      entities.choreStacks,
      rawLoaderData.targetChoreStack,
    ),
    targetChoreStackInfo: targetChoreStackInfo && {
      ...targetChoreStackInfo,
      chores: latestEntities(entities.chores, targetChoreStackInfo.chores),
    },
    stackInboxTasks: latestEntities(
      entities.inboxTasks,
      rawLoaderData.stackInboxTasks,
    ),
    choreStackInboxTasks: latestEntities(
      entities.inboxTasks,
      rawLoaderData.choreStackInboxTasks,
    ),
    activityTimeEventBlocks: latestEntities(
      entities.timeEventBlocks,
      rawLoaderData.activityTimeEventBlocks,
    ),
  };
  const timePlan = parentLoaderData.timePlan;

  const topLevelInfo = useContext(TopLevelInfoContext);

  // Saving the properties of the activity or of what it targets is a local
  // edit: it shows up in the plan right away, and going back to the plan
  // doesn't reload it.
  const navigate = useNavigate();
  // The activity's own rows save as they change (ADR 0029), and the time
  // plan loads again.
  const kindRow = useInlineRow({
    action: UPDATE_ACTIVITY_ACTION,
    row: "kind",
    saved: loaderData.timePlanActivity.kind,
    toFields: (value: TimePlanActivityKind) => ({
      refId: loaderData.timePlanActivity.ref_id,
      kind: value,
    }),
  });
  const feasabilityRow = useInlineRow({
    action: UPDATE_ACTIVITY_ACTION,
    row: "feasability",
    saved: loaderData.timePlanActivity.feasability,
    toFields: (value: TimePlanActivityFeasability) => ({
      refId: loaderData.timePlanActivity.ref_id,
      feasability: value,
    }),
  });
  // Regen reloads the view. Saving a habit or chore in a way that changes what
  // it generates offers one, since its current tasks keep the old settings.
  const { regen } = useRegen();
  const { run: runArchiveActivity } = useTimePlanMutation(
    ARCHIVE_TIME_PLAN_ACTIVITY,
  );
  const { run: runRemoveActivity } = useTimePlanMutation(
    REMOVE_TIME_PLAN_ACTIVITY,
  );
  const { run: runArchiveTimeEvent } = useTimePlanMutation(ARCHIVE_TIME_EVENT);
  // Creating a note shows its editor right away; the notes made here are
  // kept until the panel loads them itself.
  const { runForResult: runCreateNote } = useTimePlanMutation(CREATE_NOTE);
  const [createdNotes, setCreatedNotes] = useState<Record<string, Note>>({});
  // A target's note, or the one just made here, until the panel loads it.
  const noteOf = (
    info: { note?: Note | null } | null | undefined,
    target: { ref_id: string } | null | undefined,
    ownerTag: NamedEntityTag,
  ): Note | null =>
    info?.note ??
    (target
      ? createdNotes[createdNoteKey(ownerTag, target.ref_id)]
      : undefined) ??
    null;
  const targetBigPlanNote = noteOf(
    loaderData.targetBigPlanInfo,
    loaderData.targetBigPlan,
    NamedEntityTag.BIG_PLAN,
  );
  const targetTodoTaskNote = noteOf(
    loaderData.targetTodoTaskInfo,
    loaderData.targetTodoTask,
    NamedEntityTag.TODO_TASK,
  );
  const targetHabitNote = noteOf(
    loaderData.targetHabitInfo,
    loaderData.targetHabit,
    NamedEntityTag.HABIT,
  );
  const targetHabitStackNote = noteOf(
    loaderData.targetHabitStackInfo,
    loaderData.targetHabitStack,
    NamedEntityTag.HABIT_STACK,
  );
  const targetChoreStackNote = noteOf(
    loaderData.targetChoreStackInfo,
    loaderData.targetChoreStack,
    NamedEntityTag.CHORE_STACK,
  );
  const targetChoreNote = noteOf(
    loaderData.targetChoreInfo,
    loaderData.targetChore,
    NamedEntityTag.CHORE,
  );
  const targetHabit = loaderData.targetHabit;
  const targetChore = loaderData.targetChore;
  const activityTarget = loaderData.timePlanActivity.target;
  const openTimeEventRefId = query.get(TIME_PLAN_ACTIVITY_TIME_EVENT_PARAM);
  const intentHandlers = useMemo(() => {
    const timePlanLocation = withTimePlanView(
      `/app/workspace/apps/time-plans/${id}`,
      timePlanView,
    );
    const handlers: Record<string, IntentHandler> = {};
    const modifiedTime = () => new Date().toISOString();
    if (targetHabit) {
      handlers["target-habit-gen"] = () => {
        void regen("habit", targetHabit.ref_id);
      };
    }
    if (targetChore) {
      handlers["target-chore-gen"] = () => {
        void regen("chore", targetChore.ref_id);
      };
    }
    handlers["archive"] = () => {
      runArchiveActivity({
        refId: activityId as string,
        modifiedTime: modifiedTime(),
      });
      navigate(timePlanLocation);
    };
    handlers["remove"] = () => {
      runRemoveActivity({ refId: activityId as string });
      navigate(timePlanLocation);
    };
    // Remove Event removes the time event the calendar opened the panel on.
    if (openTimeEventRefId !== null) {
      handlers["remove-time-event"] = () => {
        runArchiveTimeEvent({
          refId: openTimeEventRefId,
          modifiedTime: modifiedTime(),
        });
        navigate(
          withTimePlanView(
            `/app/workspace/apps/time-plans/${id}/${activityId}`,
            timePlanView,
          ),
        );
      };
    }
    const noteOwners: Array<[string, NamedEntityTag]> = [
      ["target-big-plan-create-note", NamedEntityTag.BIG_PLAN],
      ["target-todo-task-create-note", NamedEntityTag.TODO_TASK],
      ["target-habit-create-note", NamedEntityTag.HABIT],
      ["target-habit-stack-create-note", NamedEntityTag.HABIT_STACK],
      ["target-chore-stack-create-note", NamedEntityTag.CHORE_STACK],
      ["target-chore-create-note", NamedEntityTag.CHORE],
    ];
    for (const [intent, ownerTag] of noteOwners) {
      handlers[intent] = () => {
        const ownerRefId = entityLinkRefIdFromWire(activityTarget);
        void runCreateNote({ ownerTag, ownerRefId }).then((result) => {
          if (result !== null) {
            setCreatedNotes((notes) => ({
              ...notes,
              [createdNoteKey(ownerTag, ownerRefId)]: result.new_note,
            }));
          }
        });
      };
    }
    return handlers;
  }, [
    runArchiveActivity,
    runRemoveActivity,
    runArchiveTimeEvent,
    runCreateNote,
    regen,
    activityTarget,
    navigate,
    id,
    activityId,
    timePlanView,
    targetHabit,
    targetChore,
    openTimeEventRefId,
  ]);
  // Every intent is a local edit or a regen, which report their errors in a
  // snackbar; the panel has no action of its own.
  const actionData = undefined;
  const navigation = useNavigation();
  const isBigScreen = useBigScreen();

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.timePlanActivity.archived &&
    accessStatusAllowsWriterOrAbove(parentLoaderData.accessStatus);

  const sortedBigPlanInboxTasks = sortInboxTasksNaturally(
    loaderData.targetBigPlanInfo?.inbox_tasks ?? [],
    { dueDateAscending: false },
  );

  // Marking a card done or not done is a local edit, like the panel's other
  // edits.
  const { run: runUpdateInboxTaskStatus } = useTimePlanMutation(
    UPDATE_INBOX_TASK_STATUS,
  );

  const sortedHabitInboxTasks = sortInboxTasksNaturally(
    loaderData.targetHabitInfo?.inbox_tasks ?? [],
    { dueDateAscending: false },
  );
  const habitMoreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  if (loaderData.targetHabit && loaderData.targetHabitInfo) {
    for (const inboxTask of loaderData.targetHabitInfo.inbox_tasks) {
      habitMoreInfoByRefId[inboxTask.ref_id] = {
        habit: loaderData.targetHabit,
        habitStack: loaderData.targetHabitInfo.stack ?? undefined,
        owner: loaderData.targetHabitInfo.owner,
        accessStatus: loaderData.targetHabitInfo.access_status ?? undefined,
      };
    }
  }

  const sortedChoreInboxTasks = sortInboxTasksNaturally(
    loaderData.targetChoreInfo?.inbox_tasks ?? [],
    { dueDateAscending: false },
  );

  const sortedStackHabits = sortHabitsNaturally(
    loaderData.targetHabitStackInfo?.habits ?? [],
  );
  const sortedStackInboxTasks = sortInboxTasksNaturally(
    loaderData.stackInboxTasks,
    { dueDateAscending: false },
  );
  const sortedStackChores = sortChoresNaturally(
    loaderData.targetChoreStackInfo?.chores ?? [],
  );
  const sortedChoreStackInboxTasks = sortInboxTasksNaturally(
    loaderData.choreStackInboxTasks,
    { dueDateAscending: false },
  );
  const stackMoreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  if (loaderData.targetHabitStack && loaderData.targetHabitStackInfo) {
    const stackHabitsByRefId = new Map(
      loaderData.targetHabitStackInfo.habits.map((habit) => [
        habit.ref_id,
        habit,
      ]),
    );
    for (const inboxTask of loaderData.stackInboxTasks) {
      const habit = stackHabitsByRefId.get(
        entityLinkRefIdFromWire(inboxTask.owner),
      );
      stackMoreInfoByRefId[inboxTask.ref_id] = {
        habit,
        habitStack: loaderData.targetHabitStack,
        owner: loaderData.targetHabitStackInfo.owner,
        accessStatus:
          loaderData.targetHabitStackInfo.access_status ?? undefined,
      };
    }
  }

  const choreStackMoreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  if (loaderData.targetChoreStack && loaderData.targetChoreStackInfo) {
    const stackChoresByRefId = new Map(
      loaderData.targetChoreStackInfo.chores.map((chore) => [
        chore.ref_id,
        chore,
      ]),
    );
    for (const inboxTask of loaderData.choreStackInboxTasks) {
      const chore = stackChoresByRefId.get(
        entityLinkRefIdFromWire(inboxTask.owner),
      );
      choreStackMoreInfoByRefId[inboxTask.ref_id] = {
        chore,
        owner: loaderData.targetChoreStackInfo.owner,
        accessStatus:
          loaderData.targetChoreStackInfo.access_status ?? undefined,
      };
    }
  }

  const markCardDone = (it: InboxTask) => markCard(it, InboxTaskStatus.DONE);
  const markCardNotDone = (it: InboxTask) =>
    markCard(it, InboxTaskStatus.NOT_DONE);

  function markCard(it: InboxTask, status: InboxTaskStatus) {
    runUpdateInboxTaskStatus({
      refId: it.ref_id,
      status,
      eisen: null,
      modifiedTime: new Date().toISOString(),
    });
  }

  // A stack's time events are its own and those of its members' activities.
  const memberActivities = [
    ...(loaderData.targetHabitStack && loaderData.targetHabitStackInfo
      ? habitActivitiesForStackMembers(
          parentLoaderData.activities,
          loaderData.targetHabitStackInfo.habits,
        )
      : []),
    ...(loaderData.targetChoreStack && loaderData.targetChoreStackInfo
      ? choreActivitiesForStackMembers(
          parentLoaderData.activities,
          loaderData.targetChoreStackInfo.chores,
        )
      : []),
  ];
  const activityTimeEventBlocks = withMemberBlocks(
    loaderData.activityTimeEventBlocks,
    memberActivities,
    parentLoaderData.activityTimeEventBlocks,
  );
  const activityTimeEventEntries = activityTimeEventBlocks.map((block) => ({
    time_event_in_tz: timeEventInDayBlockToTimezone(
      block,
      topLevelInfo.user.timezone,
    ),
    entry: {
      time_plan_activity: loaderData.timePlanActivity,
      target_inbox_task: loaderData.targetInboxTask,
      target_big_plan: loaderData.targetBigPlan,
      target_todo_task: loaderData.targetTodoTask,
      target_habit: loaderData.targetHabit,
      target_habit_stack: loaderData.targetHabitStack,
      target_chore: loaderData.targetChore,
      target_chore_stack: loaderData.targetChoreStack,
      time_events: [block],
    },
  }));
  const sortedActivityTimeEventEntries = sortInboxTaskTimeEventsNaturally(
    activityTimeEventEntries,
  );
  const calendarTimeEventRefId = openTimeEventRefId;
  const calendarTimeEvent = activityTimeEventBlocks.find(
    (block) => block.ref_id === calendarTimeEventRefId,
  );

  let newActivityTimeEventLocation: string | undefined = undefined;
  if (
    timePlan.period === RecurringTaskPeriod.DAILY ||
    timePlan.period === RecurringTaskPeriod.WEEKLY
  ) {
    const params = new URLSearchParams({
      timePlanActivityRefId: activityId as string,
      date: timePlan.start_date,
    });
    newActivityTimeEventLocation = withTimePlanView(
      `/app/workspace/apps/time-plans/${id}/new-activity-time-event?${params.toString()}`,
      timePlanView,
    );
  }

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="time-plan-activity"
      key={`time-plan-${id}/activity-${activityId}`}
      entityType={NamedEntityTag.TIME_PLAN_ACTIVITY}
      entityRefId={loaderData.timePlanActivity.ref_id}
      fakeKey={`time-plan-${id}/activity-${activityId}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.timePlanActivity.archived}
      returnLocation={withTimePlanView(
        `/app/workspace/apps/time-plans/${id}`,
        timePlanView,
      )}
      intentHandlers={intentHandlers}
    >
      <GlobalError actionResult={actionData} />
      <StrataSection
        fixed
        id="time-plan-activity-properties"
        title="Properties"
      >
        <Stack
          spacing={1.25}
          useFlexGap
          direction={isBigScreen ? "row" : "column"}
        >
          <FormControl fullWidth>
            <InlineRowField id="kind" label="Kind" row={kindRow}>
              <TimePlanActivitKindSelect
                labelId="inline-row-kind-label"
                name="kind"
                defaultValue={kindRow.value}
                inputsEnabled={inputsEnabled}
                onChange={(value) => kindRow.commit(value)}
              />
            </InlineRowField>
          </FormControl>

          <FormControl fullWidth>
            <InlineRowField
              id="feasability"
              label="Feasability"
              row={feasabilityRow}
            >
              <TimePlanActivityFeasabilitySelect
                labelId="inline-row-feasability-label"
                name="feasability"
                defaultValue={feasabilityRow.value}
                inputsEnabled={inputsEnabled}
                onChange={(value) => feasabilityRow.commit(value)}
              />
            </InlineRowField>
          </FormControl>
        </Stack>
      </StrataSection>

      {loaderData.targetInboxTask && loaderData.targetInboxTaskInfo && (
        <>
          <InboxTaskInlineEditor
            // Its rows save on its own page (ADR 0029); the time plan loads again.
            action={`/app/workspace/core/inbox-tasks/${loaderData.targetInboxTask.ref_id}`}
            actions={
              <EntityPageLink
                id="target-inbox-task"
                text="Inbox Task"
                link={`/app/workspace/core/inbox-tasks/${loaderData.targetInboxTask.ref_id}`}
              />
            }
            title="Inbox Task"
            topLevelInfo={topLevelInfo}
            inputsEnabled={
              inputsEnabled && !loaderData.targetInboxTask.archived
            }
            inboxTask={loaderData.targetInboxTask}
            inboxTaskInfo={loaderData.targetInboxTaskInfo}
          />
        </>
      )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.BIG_PLANS,
      ) &&
        loaderData.targetBigPlan &&
        loaderData.targetBigPlanInfo && (
          <>
            <BigPlanInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/big-plans/${loaderData.targetBigPlan.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-big-plan"
                  text="Big Plan"
                  link={`/app/workspace/apps/big-plans/${loaderData.targetBigPlan.ref_id}`}
                />
              }
              title="Big Plan"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              allBigPlans={loaderData.allBigPlans ?? []}
              allTags={loaderData.allTags}
              tags={loaderData.targetBigPlanInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetBigPlanInfo.contacts}
              location={loaderData.targetBigPlanInfo.location ?? null}
              inputsEnabled={
                inputsEnabled && !loaderData.targetBigPlan.archived
              }
              entityOwner={loaderData.targetBigPlanInfo.owner}
              bigPlan={loaderData.targetBigPlan}
              bigPlanInfo={loaderData.targetBigPlanInfo}
            />

            <TargetNoteSection
              id="target-big-plan-note-section"
              actionsId="target-big-plan-note"
              createIntent="target-big-plan-create-note"
              note={targetBigPlanNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />

            <StrataSection
              items={sortedBigPlanInboxTasks.length}
              split={{ size: 2 }}
              id="target-big-plan-inbox-tasks"
              title="Inbox Tasks"
              actions={
                <SectionActions
                  id="target-big-plan-inbox-tasks"
                  topLevelInfo={topLevelInfo}
                  inputsEnabled={inputsEnabled}
                  actions={[
                    NavMultipleSpread({
                      navs: [
                        // The panel can show an archived big plan, but the
                        // pages below load it without archived entities.
                        ...(timePlanAllowsInboxTasks(timePlan) &&
                        !loaderData.targetBigPlan.archived
                          ? [
                              NavSingle({
                                text: "New Inbox Task",
                                link: withTimePlanView(
                                  `/app/workspace/apps/time-plans/${id}/new-big-plan-inbox-task?bigPlanRefId=${loaderData.targetBigPlan.ref_id}&parentActivityRefId=${activityId}`,
                                  timePlanView,
                                ),
                                highlight: true,
                              }),
                              NavSingle({
                                text: "From Big Plan Inbox Tasks",
                                link: withTimePlanView(
                                  `/app/workspace/apps/time-plans/${id}/add-from-big-plan-inbox-tasks?bigPlanRefId=${loaderData.targetBigPlan.ref_id}&timePlanActivityRefId=${activityId}`,
                                  timePlanView,
                                ),
                              }),
                            ]
                          : []),
                      ],
                    }),
                  ]}
                />
              }
            >
              {sortedBigPlanInboxTasks.length > 0 && (
                <InboxTaskStack
                  topLevelInfo={topLevelInfo}
                  showOptions={{
                    showStatus: true,
                    showEisen: true,
                    showDifficulty: true,
                    showActionableDate: true,
                    showDueDate: true,
                    showHandleMarkDone: true,
                    showHandleMarkNotDone: true,
                  }}
                  inboxTasks={sortedBigPlanInboxTasks}
                  onCardMarkDone={markCardDone}
                  onCardMarkNotDone={markCardNotDone}
                />
              )}
            </StrataSection>
          </>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.TODO_TASK,
      ) &&
        loaderData.targetTodoTask &&
        loaderData.targetTodoTaskInfo && (
          <>
            <TodoTaskInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/todos/${loaderData.targetTodoTask.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-todo-task"
                  text="Todo"
                  link={`/app/workspace/apps/todos/${loaderData.targetTodoTask.ref_id}`}
                />
              }
              title="Todo"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              aspect={loaderData.targetTodoTaskInfo.aspect}
              chapter={loaderData.targetTodoTaskInfo.chapter}
              goal={loaderData.targetTodoTaskInfo.goal}
              allTags={loaderData.allTags}
              tags={loaderData.targetTodoTaskInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetTodoTaskInfo.contacts}
              location={loaderData.targetTodoTaskInfo.location ?? null}
              inputsEnabled={
                inputsEnabled && !loaderData.targetTodoTask.archived
              }
              entityOwner={loaderData.targetTodoTaskInfo.owner}
              todoTask={loaderData.targetTodoTask}
              inboxTask={loaderData.targetTodoTaskInfo.inbox_task}
            />

            <TargetNoteSection
              id="target-todo-note-section"
              actionsId="target-todo-task-note"
              createIntent="target-todo-task-create-note"
              note={targetTodoTaskNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />
          </>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.HABITS,
      ) &&
        loaderData.targetHabit &&
        loaderData.targetHabitInfo && (
          <>
            <HabitInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/habits/habits/${loaderData.targetHabit.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-habit"
                  text="Habit"
                  link={`/app/workspace/apps/habits/habits/${loaderData.targetHabit.ref_id}`}
                  actions={[
                    ActionSingle({
                      text: "Gen",
                      value: "target-habit-gen",
                      highlight: false,
                    }),
                  ]}
                  inputsEnabled={
                    inputsEnabled && !loaderData.targetHabit.archived
                  }
                />
              }
              title="Habit"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              allTags={loaderData.allTags}
              tags={loaderData.targetHabitInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetHabitInfo.contacts}
              location={loaderData.targetHabitInfo.location ?? null}
              inputsEnabled={inputsEnabled && !loaderData.targetHabit.archived}
              entityOwner={loaderData.targetHabitInfo.owner}
              habit={loaderData.targetHabit}
              allStacks={loaderData.allStacks}
              aspect={loaderData.targetHabitInfo.aspect}
              chapter={loaderData.targetHabitInfo.chapter}
              goal={loaderData.targetHabitInfo.goal}
            />

            <TargetNoteSection
              id="target-habit-note-section"
              actionsId="target-habit-note"
              createIntent="target-habit-create-note"
              note={targetHabitNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />

            <StrataSection
              items={sortedHabitInboxTasks.length}
              split={{ size: 2 }}
              id="target-habit-inbox-tasks"
              title="Inbox Tasks"
              actions={
                <SectionActions
                  id="target-habit-inbox-tasks"
                  topLevelInfo={topLevelInfo}
                  inputsEnabled={inputsEnabled}
                  actions={[
                    ...(timePlanAllowsInboxTasks(timePlan)
                      ? [
                          NavMultipleSpread({
                            navs: [
                              NavSingle({
                                text: "From Habit Inbox Tasks",
                                link: withTimePlanView(
                                  `/app/workspace/apps/time-plans/${id}/add-from-habit-inbox-tasks?habitRefId=${loaderData.targetHabit.ref_id}&timePlanActivityRefId=${activityId}`,
                                  timePlanView,
                                ),
                              }),
                            ],
                          }),
                        ]
                      : []),
                  ]}
                />
              }
            >
              {sortedHabitInboxTasks.length > 0 && (
                <InboxTaskStack
                  topLevelInfo={topLevelInfo}
                  showOptions={{
                    showStatus: true,
                    showDueDate: true,
                    showHandleMarkDone: true,
                    showHandleMarkNotDone: true,
                  }}
                  inputsEnabled={inputsEnabled}
                  inboxTasks={sortedHabitInboxTasks}
                  moreInfoByRefId={habitMoreInfoByRefId}
                  onCardMarkDone={markCardDone}
                  onCardMarkNotDone={markCardNotDone}
                />
              )}
            </StrataSection>
          </>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.HABITS,
      ) &&
        loaderData.targetHabitStack &&
        loaderData.targetHabitStackInfo && (
          <>
            <HabitStackInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/habits/stacks/${loaderData.targetHabitStack.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-habit-stack"
                  text="Habit Stack"
                  link={`/app/workspace/apps/habits/stacks/${loaderData.targetHabitStack.ref_id}`}
                />
              }
              title="Habit Stack"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              allHabits={loaderData.allHabits}
              habits={loaderData.targetHabitStackInfo.habits}
              allTags={loaderData.allTags}
              tags={loaderData.targetHabitStackInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetHabitStackInfo.contacts}
              location={loaderData.targetHabitStackInfo.location ?? null}
              inputsEnabled={
                inputsEnabled && !loaderData.targetHabitStack.archived
              }
              entityOwner={loaderData.targetHabitStackInfo.owner}
              habitStack={loaderData.targetHabitStack}
              aspect={loaderData.targetHabitStackInfo.aspect}
              chapter={loaderData.targetHabitStackInfo.chapter}
              goal={loaderData.targetHabitStackInfo.goal}
            />

            <StrataSection
              id="target-habit-stack-habits"
              items={sortedStackHabits.length}
              split={{ size: 2 }}
              title="Habits"
            >
              <EntityStack>
                {sortedStackHabits.map((habit) => (
                  <EntityCard
                    key={`habit-${habit.ref_id}`}
                    entityId={`habit-${habit.ref_id}`}
                  >
                    <EntityLink
                      to={`/app/workspace/apps/habits/habits/${habit.ref_id}`}
                    >
                      <EntityNameComponent name={habit.name} />
                      <PeriodTag period={habit.gen_params.period} />
                    </EntityLink>
                  </EntityCard>
                ))}
              </EntityStack>
            </StrataSection>

            <TargetNoteSection
              id="target-habit-stack-note-section"
              actionsId="target-habit-stack-note"
              createIntent="target-habit-stack-create-note"
              note={targetHabitStackNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />

            <StrataSection
              items={sortedStackInboxTasks.length}
              split={{ size: 2 }}
              id="target-habit-stack-inbox-tasks"
              title="Inbox Tasks"
            >
              {sortedStackInboxTasks.length > 0 && (
                <InboxTaskStack
                  topLevelInfo={topLevelInfo}
                  showOptions={{
                    showStatus: true,
                    showDueDate: true,
                    showHandleMarkDone: true,
                    showHandleMarkNotDone: true,
                  }}
                  inputsEnabled={inputsEnabled}
                  inboxTasks={sortedStackInboxTasks}
                  moreInfoByRefId={stackMoreInfoByRefId}
                  onCardMarkDone={markCardDone}
                  onCardMarkNotDone={markCardNotDone}
                />
              )}
            </StrataSection>
          </>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.CHORES,
      ) &&
        loaderData.targetChoreStack &&
        loaderData.targetChoreStackInfo && (
          <>
            <ChoreStackInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/chores/stacks/${loaderData.targetChoreStack.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-chore-stack"
                  text="Chore Stack"
                  link={`/app/workspace/apps/chores/stacks/${loaderData.targetChoreStack.ref_id}`}
                />
              }
              title="Chore Stack"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              allChores={loaderData.allChores}
              chores={loaderData.targetChoreStackInfo.chores}
              allTags={loaderData.allTags}
              tags={loaderData.targetChoreStackInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetChoreStackInfo.contacts}
              location={loaderData.targetChoreStackInfo.location ?? null}
              inputsEnabled={
                inputsEnabled && !loaderData.targetChoreStack.archived
              }
              entityOwner={loaderData.targetChoreStackInfo.owner}
              choreStack={loaderData.targetChoreStack}
              aspect={loaderData.targetChoreStackInfo.aspect}
              chapter={loaderData.targetChoreStackInfo.chapter}
              goal={loaderData.targetChoreStackInfo.goal}
            />

            <StrataSection
              id="target-chore-stack-chores"
              items={sortedStackChores.length}
              split={{ size: 2 }}
              title="Chores"
            >
              <EntityStack>
                {sortedStackChores.map((chore) => (
                  <EntityCard
                    key={`chore-${chore.ref_id}`}
                    entityId={`chore-${chore.ref_id}`}
                  >
                    <EntityLink
                      to={`/app/workspace/apps/chores/chores/${chore.ref_id}`}
                    >
                      <EntityNameComponent name={chore.name} />
                      <PeriodTag period={chore.gen_params.period} />
                    </EntityLink>
                  </EntityCard>
                ))}
              </EntityStack>
            </StrataSection>

            <TargetNoteSection
              id="target-chore-stack-note-section"
              actionsId="target-chore-stack-note"
              createIntent="target-chore-stack-create-note"
              note={targetChoreStackNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />

            <StrataSection
              items={sortedChoreStackInboxTasks.length}
              split={{ size: 2 }}
              id="target-chore-stack-inbox-tasks"
              title="Inbox Tasks"
            >
              {sortedChoreStackInboxTasks.length > 0 && (
                <InboxTaskStack
                  topLevelInfo={topLevelInfo}
                  showOptions={{
                    showStatus: true,
                    showDueDate: true,
                    showHandleMarkDone: true,
                    showHandleMarkNotDone: true,
                  }}
                  inputsEnabled={inputsEnabled}
                  inboxTasks={sortedChoreStackInboxTasks}
                  moreInfoByRefId={choreStackMoreInfoByRefId}
                  onCardMarkDone={markCardDone}
                  onCardMarkNotDone={markCardNotDone}
                />
              )}
            </StrataSection>
          </>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.CHORES,
      ) &&
        loaderData.targetChore &&
        loaderData.targetChoreInfo && (
          <>
            <ChoreInlineEditor
              // Its rows save on its own page (ADR 0029); the time plan loads again.
              action={`/app/workspace/apps/chores/chores/${loaderData.targetChore.ref_id}`}
              actions={
                <EntityPageLink
                  id="target-chore"
                  text="Chore"
                  link={`/app/workspace/apps/chores/chores/${loaderData.targetChore.ref_id}`}
                  actions={[
                    ActionSingle({
                      text: "Gen",
                      value: "target-chore-gen",
                      highlight: false,
                    }),
                  ]}
                  inputsEnabled={
                    inputsEnabled && !loaderData.targetChore.archived
                  }
                />
              }
              title="Chore"
              topLevelInfo={topLevelInfo}
              lifePlan={loaderData.lifePlan}
              allAspects={loaderData.allAspects ?? []}
              allChapters={loaderData.allChapters ?? []}
              allGoals={loaderData.allGoals ?? []}
              allMilestones={loaderData.allMilestones ?? []}
              allTags={loaderData.allTags}
              tags={loaderData.targetChoreInfo.tags}
              allContacts={loaderData.allContacts}
              contacts={loaderData.targetChoreInfo.contacts}
              location={loaderData.targetChoreInfo.location ?? null}
              inputsEnabled={inputsEnabled && !loaderData.targetChore.archived}
              entityOwner={loaderData.targetChoreInfo.owner}
              chore={loaderData.targetChore}
              allStacks={loaderData.allChoreStacks}
              aspect={loaderData.targetChoreInfo.aspect}
              chapter={loaderData.targetChoreInfo.chapter}
              goal={loaderData.targetChoreInfo.goal}
            />

            <TargetNoteSection
              id="target-chore-note-section"
              actionsId="target-chore-note"
              createIntent="target-chore-create-note"
              note={targetChoreNote}
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
            />

            <StrataSection
              items={sortedChoreInboxTasks.length}
              split={{ size: 2 }}
              id="target-chore-inbox-tasks"
              title="Inbox Tasks"
              actions={
                <SectionActions
                  id="target-chore-inbox-tasks"
                  topLevelInfo={topLevelInfo}
                  inputsEnabled={inputsEnabled}
                  actions={[
                    ...(timePlanAllowsInboxTasks(timePlan)
                      ? [
                          NavMultipleSpread({
                            navs: [
                              NavSingle({
                                text: "From Chore Inbox Tasks",
                                link: withTimePlanView(
                                  `/app/workspace/apps/time-plans/${id}/add-from-chore-inbox-tasks?choreRefId=${loaderData.targetChore.ref_id}&timePlanActivityRefId=${activityId}`,
                                  timePlanView,
                                ),
                              }),
                            ],
                          }),
                        ]
                      : []),
                  ]}
                />
              }
            >
              {sortedChoreInboxTasks.length > 0 && (
                <InboxTaskStack
                  topLevelInfo={topLevelInfo}
                  showOptions={{
                    showStatus: true,
                    showDueDate: true,
                    showHandleMarkDone: true,
                    showHandleMarkNotDone: true,
                  }}
                  inputsEnabled={inputsEnabled}
                  inboxTasks={sortedChoreInboxTasks}
                  onCardMarkDone={markCardDone}
                  onCardMarkNotDone={markCardNotDone}
                />
              )}
            </StrataSection>
          </>
        )}

      {calendarTimeEvent && (
        <>
          {/* Its rows save on the time block's own page (ADR 0029). */}
          <TimeEventInDayBlockInlineEditor
            key={calendarTimeEvent.ref_id}
            action={timeEventInDayBlockLocation(calendarTimeEvent.ref_id)}
            title="Time Event"
            name={timePlanActivityTargetNameForEvent(
              loaderData.targetInboxTask,
              loaderData.targetBigPlan,
              loaderData.timePlanActivity.ref_id,
              loaderData.targetTodoTask,
              loaderData.targetHabit,
              loaderData.targetChore,
              loaderData.targetHabitStack,
              loaderData.targetChoreStack,
            )}
            inDayBlock={calendarTimeEvent}
            timezone={topLevelInfo.user.timezone}
            inputsEnabled={inputsEnabled && !calendarTimeEvent.archived}
            actions={
              <SectionActions
                id="time-event-in-day-block-properties"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled && !calendarTimeEvent.archived}
                actions={[
                  ActionSingle({
                    text: "Remove Event",
                    value: "remove-time-event",
                  }),
                ]}
              />
            }
          />
        </>
      )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.SCHEDULE,
      ) && (
        <TimeEventInDayBlockStack
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          title="Activity Time Events"
          createLocation={newActivityTimeEventLocation}
          entries={sortedActivityTimeEventEntries}
        />
      )}
    </EntityPanel>
  );
}

/**
 * The time events of an activity, and those of the activities of the members
 * of the stack it is for, each once.
 */
function withMemberBlocks(
  own: TimeEventInDayBlock[],
  memberActivities: TimePlanActivity[],
  planBlocks: TimeEventInDayBlock[],
): TimeEventInDayBlock[] {
  const memberActivityRefIds = new Set(
    memberActivities.map((activity) => activity.ref_id),
  );
  const blocks = [...own];
  for (const block of planBlocks) {
    const { refId } = parseEntityLinkStd(block.owner);
    if (
      memberActivityRefIds.has(refId) &&
      !blocks.some((existing) => existing.ref_id === block.ref_id)
    ) {
      blocks.push(block);
    }
  }
  return blocks;
}

/** The note of what an activity is for, with a button to make one. */
function TargetNoteSection(props: {
  id: string;
  actionsId: string;
  createIntent: string;
  note: Note | null;
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
}) {
  return (
    <StrataSection
      id={props.id}
      items={props.note ? 1 : 0}
      title="Note"
      actions={
        <SectionActions
          id={props.actionsId}
          topLevelInfo={props.topLevelInfo}
          inputsEnabled={props.inputsEnabled}
          actions={[
            ActionSingle({
              text: "Create",
              value: props.createIntent,
              highlight: false,
              disabled: props.note !== null,
            }),
          ]}
        />
      }
    >
      {props.note && (
        <EntityNoteEditor
          initialNote={props.note}
          inputsEnabled={props.inputsEnabled}
        />
      )}
    </StrataSection>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/time-plans",
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find activity ${params.activityId} in time plan ${params.id}!`,
    error: (params) =>
      `There was an error loading activity ${params.activityId} in time plan ${params.id}! Please try again!`,
  },
);

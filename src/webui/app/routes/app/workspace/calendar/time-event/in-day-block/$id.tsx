import type {
  BigPlanSummary,
  ChapterSummary,
  GoalSummary,
  InboxTask,
  InboxTaskFindResultEntry,
  LifePlan,
  MilestoneSummary,
  AspectSummary,
  Contact,
  Tag,
} from "@jupiter/webapi-client";
import { useMarkInboxTask } from "@jupiter/core/common/sub/inbox_tasks/use-mark-inbox-task";
import { InboxTaskStatus, NamedEntityTag } from "@jupiter/webapi-client";
import {
  BIG_PLAN,
  CHORE,
  HABIT,
} from "@jupiter/core/common/sub/inbox_tasks/parent-link-namespace";
import { timePlanActivityTargetNameForEvent } from "@jupiter/core/apps/time_plans/sub/activity/root";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import {
  isTimeEventInDayBlockEditable,
  parseTimeEventBufferMins,
  timeEventInDayBlockOwnerTheType,
  timeEventInDayBlockParamsToUtc,
} from "@jupiter/core/common/sub/time_events/time-event";
import { BigPlanInlineEditor } from "@jupiter/core/apps/big_plans/component/inline-editor";
import { EntityPageLink } from "@jupiter/core/infra/component/entity-page-link";
import { InboxTaskInlineEditor } from "@jupiter/core/common/sub/inbox_tasks/component/inline-editor";
import {
  inboxTaskFindEntryToParent,
  sortInboxTasksNaturally,
  type InboxTaskParent,
} from "#/core/common/sub/inbox_tasks/root";
import { InboxTaskStack } from "@jupiter/core/common/sub/inbox_tasks/component/stack";
import { TodoTaskInlineEditor } from "@jupiter/core/apps/todo/components/inline-editor";
import { calendarLeafReturnLocation } from "@jupiter/core/apps/calendar/component/calendar-navigation";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import {
  TimeEventInDayBlockInlineEditor,
  timeEventInDayBlockLocation,
} from "@jupiter/core/common/sub/time_events/sub/in_day_block/component/inline-editor";
import { TimeEventSourceLink } from "@jupiter/core/common/sub/time_events/component/source-link";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { basicShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    row: z.literal("start"),
    userTimezone: z.string(),
    startDate: z.string(),
    startTimeInDay: z.string(),
  }),
  z.object({
    row: z.literal("duration"),
    durationMins: z.string().transform((v) => parseInt(v, 10)),
  }),
  z.object({
    row: z.literal("buffers"),
    bufferBeforeMins: z.string().optional(),
    bufferAfterMins: z.string().optional(),
  }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Time event"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    // Everything but the summaries, contacts and tags depends on the in-day
    // block's own load (and then on the activity's panel load), so that part
    // chains off the block load while the independent calls run concurrently.
    const detailsPromise = apiClient.timeEvents
      .timeEventInDayBlockLoad({
        ref_id: id,
        allow_archived: true,
      })
      .then(async (response) => {
        // An event on an activity takes what it shows from the activity's target;
        // the panel load has the target's details without what this page doesn't
        // show (streak marks, publish entities).
        const timePlanActivity = response.time_plan_activity ?? null;
        const activityResult = timePlanActivity
          ? await apiClient.timePlans.timePlanActivityLoadForPanel({
              ref_id: timePlanActivity.ref_id,
              allow_archived: true,
            })
          : null;

        const [loadedBigPlanResult, loadedTodoTaskResult] = await Promise.all([
          response.big_plan && !activityResult?.target_big_plan_info
            ? apiClient.bigPlans.bigPlanLoad({
                ref_id: response.big_plan.ref_id,
                allow_archived: true,
              })
            : Promise.resolve(null),
          response.todo_task && !activityResult?.target_todo_task_info
            ? apiClient.todo.todoTaskLoad({
                ref_id: response.todo_task.ref_id,
                allow_archived: true,
              })
            : Promise.resolve(null),
        ]);
        const bigPlanResult =
          activityResult?.target_big_plan_info ?? loadedBigPlanResult;
        const todoTaskResult =
          activityResult?.target_todo_task_info ?? loadedTodoTaskResult;

        const inboxTaskResult = activityResult?.target_inbox_task_info ?? null;
        const habit = response.habit ?? activityResult?.target_habit ?? null;
        const chore = response.chore ?? activityResult?.target_chore ?? null;

        const bigPlan =
          response.big_plan ??
          bigPlanResult?.big_plan ??
          activityResult?.target_big_plan ??
          null;

        const [
          habitInboxTaskResult,
          choreInboxTaskResult,
          bigPlanInboxTaskResult,
        ] = await Promise.all([
          habit
            ? apiClient.inboxTasks.inboxTaskFind({
                allow_archived: false,
                filter_just_workable: true,
                filter_namespace: [HABIT],
                filter_source_entity_ref_ids: [habit.ref_id],
              })
            : Promise.resolve(null),
          chore
            ? apiClient.inboxTasks.inboxTaskFind({
                allow_archived: false,
                filter_just_workable: true,
                filter_namespace: [CHORE],
                filter_source_entity_ref_ids: [chore.ref_id],
              })
            : Promise.resolve(null),
          bigPlan
            ? apiClient.inboxTasks.inboxTaskFind({
                allow_archived: false,
                filter_just_workable: true,
                filter_namespace: [BIG_PLAN],
                filter_source_entity_ref_ids: [bigPlan.ref_id],
              })
            : Promise.resolve(null),
        ]);

        const habitInboxTaskEntries: InboxTaskFindResultEntry[] =
          habitInboxTaskResult?.entries ?? [];
        const habitInboxTasks: InboxTask[] = habitInboxTaskEntries.map(
          (e) => e.inbox_task,
        );
        const choreInboxTasks: InboxTask[] =
          choreInboxTaskResult?.entries.map((e) => e.inbox_task) ?? [];
        const bigPlanInboxTasks: InboxTask[] =
          bigPlanInboxTaskResult?.entries.map((e) => e.inbox_task) ?? [];

        return {
          response,
          timePlanActivity,
          activityResult,
          bigPlanResult,
          todoTaskResult,
          inboxTaskResult,
          habit,
          chore,
          bigPlan,
          habitInboxTasks,
          habitInboxTaskEntries,
          choreInboxTasks,
          bigPlanInboxTasks,
        };
      });

    const [summaryResponse, details, allContacts, allTags] = await Promise.all([
      apiClient.application.getSummaries({
        allow_archived: false,
        include_life_plan: true,
        include_chapters: true,
        include_goals: true,
        include_workspace: true,
        include_aspects: true,
        include_big_plans: true,
      }),
      detailsPromise,
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
    ]);
    const {
      response,
      timePlanActivity,
      activityResult,
      bigPlanResult,
      todoTaskResult,
      inboxTaskResult,
      habit,
      chore,
      bigPlan,
      habitInboxTasks,
      habitInboxTaskEntries,
      choreInboxTasks,
      bigPlanInboxTasks,
    } = details;

    return {
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      lifePlan: summaryResponse.life_plan as LifePlan,
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      allChapters: summaryResponse.chapters as Array<ChapterSummary>,
      allGoals: summaryResponse.goals as Array<GoalSummary>,
      allMilestones: summaryResponse.milestones as Array<MilestoneSummary>,
      allBigPlans: summaryResponse.big_plans as Array<BigPlanSummary>,
      inDayBlock: response.in_day_block,
      scheduleEvent: response.schedule_event,
      bigPlan: bigPlan,
      bigPlanInfo: bigPlanResult,
      bigPlanInboxTasks: bigPlanInboxTasks,
      inboxTask:
        inboxTaskResult?.inbox_task ??
        activityResult?.target_inbox_task ??
        null,
      inboxTaskInfo: inboxTaskResult,
      todoTask:
        response.todo_task ??
        todoTaskResult?.todo_task ??
        activityResult?.target_todo_task ??
        null,
      todoTaskInfo: todoTaskResult,
      habit: habit,
      habitStack: activityResult?.target_habit_stack ?? null,
      habitInboxTasks: habitInboxTasks,
      habitInboxTaskEntries: habitInboxTaskEntries,
      chore: chore,
      choreInboxTasks: choreInboxTasks,
      timePlanActivity: timePlanActivity,
      allContacts: allContacts.contacts as Array<Contact>,
      allTags: allTags.tags as Array<Tag>,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again. The activity view of a time
  // plan posts its rows here too.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      const start =
        row.row === "start"
          ? timeEventInDayBlockParamsToUtc(row, row.userTimezone)
          : null;
      await apiClient.timeEvents.timeEventInDayBlockUpdate({
        ref_id: id,
        start_date: start
          ? { should_change: true, value: start.startDate }
          : { should_change: false },
        start_time_in_day: start
          ? { should_change: true, value: start.startTimeInDay ?? "" }
          : { should_change: false },
        duration_mins:
          row.row === "duration"
            ? { should_change: true, value: row.durationMins }
            : { should_change: false },
        buffer_before_mins:
          row.row === "buffers"
            ? {
                should_change: true,
                value: parseTimeEventBufferMins(row.bufferBeforeMins),
              }
            : { should_change: false },
        buffer_after_mins:
          row.row === "buffers"
            ? {
                should_change: true,
                value: parseTimeEventBufferMins(row.bufferAfterMins),
              }
            : { should_change: false },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.timeEvents.timeEventInDayBlockArchive({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "remove": {
        await apiClient.timeEvents.timeEventInDayBlockRemove({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function TimeEventInDayBlockViewOne() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.inDayBlock.archived;
  const corePropertyEditable = isTimeEventInDayBlockEditable(
    loaderData.inDayBlock.owner,
  );

  const markCard = useMarkInboxTask();

  const sortedHabitInboxTasks = sortInboxTasksNaturally(
    loaderData.habitInboxTasks,
  );
  const habitMoreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  for (const entry of loaderData.habitInboxTaskEntries) {
    habitMoreInfoByRefId[entry.inbox_task.ref_id] =
      inboxTaskFindEntryToParent(entry);
  }
  const sortedBigPlanInboxTasks = sortInboxTasksNaturally(
    loaderData.bigPlanInboxTasks,
  );
  const sortedChoreInboxTasks = sortInboxTasksNaturally(
    loaderData.choreInboxTasks,
  );

  let name = null;
  switch (timeEventInDayBlockOwnerTheType(loaderData.inDayBlock)) {
    case NamedEntityTag.SCHEDULE_EVENT_IN_DAY:
      name = loaderData.scheduleEvent!.name;
      break;

    case NamedEntityTag.BIG_PLAN:
      name = loaderData.bigPlan!.name;
      break;

    case NamedEntityTag.TODO_TASK:
      name = loaderData.todoTask!.name;
      break;

    case NamedEntityTag.HABIT:
      name = loaderData.habit!.name;
      break;

    case NamedEntityTag.CHORE:
      name = loaderData.chore!.name;
      break;

    case NamedEntityTag.TIME_PLAN_ACTIVITY:
      name = timePlanActivityTargetNameForEvent(
        loaderData.inboxTask,
        loaderData.bigPlan,
        loaderData.timePlanActivity!.ref_id,
        loaderData.todoTask,
        loaderData.habit,
        loaderData.chore,
        loaderData.habitStack,
      );
      break;

    default:
      throw new Error("Unknown time event in day owner type");
  }

  // The calendar moves the block, or stretches it, through the query.
  const slotStartDate = query.get("sourceStartDate");
  const slotStartTimeInDay = query.get("sourceStartTimeInDay");
  const slotDurationMins = query.get("sourceDurationMins");
  const calendarStart =
    slotStartDate && slotStartTimeInDay
      ? { startDate: slotStartDate, startTimeInDay: slotStartTimeInDay }
      : null;
  const calendarDurationMins = slotDurationMins
    ? parseInt(slotDurationMins, 10)
    : null;

  return (
    <EntityPanel
      kind="leaf"
      key={`time-event-in-day-block-${loaderData.inDayBlock.ref_id}`}
      fakeKey={`time-event-in-day-block-${loaderData.inDayBlock.ref_id}`}
      showArchiveAndRemoveButton={corePropertyEditable}
      inputsEnabled={inputsEnabled}
      entityNotEditable={!corePropertyEditable}
      entityArchived={loaderData.inDayBlock.archived}
      returnLocation={calendarLeafReturnLocation(query)}
    >
      <GlobalError actionResult={actionData} />
      <TimeEventInDayBlockInlineEditor
        action={timeEventInDayBlockLocation(loaderData.inDayBlock.ref_id)}
        title="Properties"
        name={name}
        nameAdornment={
          <TimeEventSourceLink timeEvent={loaderData.inDayBlock} />
        }
        inDayBlock={loaderData.inDayBlock}
        timezone={topLevelInfo.user.timezone}
        inputsEnabled={inputsEnabled && corePropertyEditable}
        calendarStart={calendarStart}
        calendarDurationMins={calendarDurationMins}
      />

      {loaderData.bigPlan && loaderData.bigPlanInfo && (
        // Its rows save on the big plan's own page (ADR 0029).
        <BigPlanInlineEditor
          action={`/app/workspace/apps/big-plans/${loaderData.bigPlan.ref_id}`}
          title="Big Plan"
          topLevelInfo={topLevelInfo}
          lifePlan={loaderData.lifePlan}
          allAspects={loaderData.allAspects}
          allChapters={loaderData.allChapters}
          allGoals={loaderData.allGoals}
          allMilestones={loaderData.allMilestones}
          allBigPlans={loaderData.allBigPlans ?? []}
          allTags={loaderData.allTags}
          tags={loaderData.bigPlanInfo.tags}
          allContacts={loaderData.allContacts}
          contacts={loaderData.bigPlanInfo.contacts}
          location={loaderData.bigPlanInfo.location ?? null}
          inputsEnabled={inputsEnabled && !loaderData.bigPlan.archived}
          entityOwner={loaderData.bigPlanInfo.owner}
          bigPlan={loaderData.bigPlan}
          bigPlanInfo={loaderData.bigPlanInfo}
          actions={
            <EntityPageLink
              id="time-event-big-plan"
              text="Big Plan"
              link={`/app/workspace/apps/big-plans/${loaderData.bigPlan.ref_id}`}
            />
          }
        />
      )}

      {loaderData.inboxTask && loaderData.inboxTaskInfo && (
        // Its rows save on the inbox task's own page (ADR 0029).
        <InboxTaskInlineEditor
          action={`/app/workspace/core/inbox-tasks/${loaderData.inboxTask.ref_id}`}
          title="Inbox Task"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled && !loaderData.inboxTask.archived}
          inboxTask={loaderData.inboxTask}
          inboxTaskInfo={loaderData.inboxTaskInfo}
          actions={
            <EntityPageLink
              id="time-event-inbox-task"
              text="Inbox Task"
              link={`/app/workspace/core/inbox-tasks/${loaderData.inboxTask.ref_id}`}
            />
          }
        />
      )}

      {loaderData.todoTask && loaderData.todoTaskInfo && (
        // Its rows save on the todo's own page (ADR 0029).
        <TodoTaskInlineEditor
          action={`/app/workspace/apps/todos/${loaderData.todoTask.ref_id}`}
          title="Todo Task"
          topLevelInfo={topLevelInfo}
          lifePlan={loaderData.lifePlan}
          allAspects={loaderData.allAspects}
          allChapters={loaderData.allChapters}
          allGoals={loaderData.allGoals}
          allMilestones={loaderData.allMilestones}
          aspect={loaderData.todoTaskInfo.aspect}
          chapter={loaderData.todoTaskInfo.chapter}
          goal={loaderData.todoTaskInfo.goal}
          allTags={loaderData.allTags}
          tags={loaderData.todoTaskInfo.tags}
          allContacts={loaderData.allContacts}
          contacts={loaderData.todoTaskInfo.contacts}
          location={loaderData.todoTaskInfo.location ?? null}
          inputsEnabled={inputsEnabled && !loaderData.todoTask.archived}
          entityOwner={loaderData.todoTaskInfo.owner}
          todoTask={loaderData.todoTask}
          inboxTask={loaderData.todoTaskInfo.inbox_task}
          actions={
            <EntityPageLink
              id="time-event-todo-task"
              text="Todo"
              link={`/app/workspace/apps/todos/${loaderData.todoTask.ref_id}`}
            />
          }
        />
      )}

      {loaderData.habit && sortedHabitInboxTasks.length > 0 && (
        <SectionCard title="Habit Inbox Tasks">
          <InboxTaskStack
            topLevelInfo={topLevelInfo}
            showOptions={{
              showStatus: true,
              showDueDate: true,
              showHandleMarkDone: true,
              showHandleMarkNotDone: true,
            }}
            inboxTasks={sortedHabitInboxTasks}
            moreInfoByRefId={habitMoreInfoByRefId}
            onCardMarkDone={(it) => markCard(it, InboxTaskStatus.DONE)}
            onCardMarkNotDone={(it) => markCard(it, InboxTaskStatus.NOT_DONE)}
          />
        </SectionCard>
      )}

      {loaderData.bigPlan && sortedBigPlanInboxTasks.length > 0 && (
        <SectionCard title="Big Plan Inbox Tasks">
          <InboxTaskStack
            topLevelInfo={topLevelInfo}
            showOptions={{
              showStatus: true,
              showDueDate: true,
              showHandleMarkDone: true,
              showHandleMarkNotDone: true,
            }}
            inboxTasks={sortedBigPlanInboxTasks}
            onCardMarkDone={(it) => markCard(it, InboxTaskStatus.DONE)}
            onCardMarkNotDone={(it) => markCard(it, InboxTaskStatus.NOT_DONE)}
          />
        </SectionCard>
      )}

      {loaderData.chore && sortedChoreInboxTasks.length > 0 && (
        <SectionCard title="Chore Inbox Tasks">
          <InboxTaskStack
            topLevelInfo={topLevelInfo}
            showOptions={{
              showStatus: true,
              showDueDate: true,
              showHandleMarkDone: true,
              showHandleMarkNotDone: true,
            }}
            inboxTasks={sortedChoreInboxTasks}
            onCardMarkDone={(it) => markCard(it, InboxTaskStatus.DONE)}
            onCardMarkNotDone={(it) => markCard(it, InboxTaskStatus.NOT_DONE)}
          />
        </SectionCard>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) => calendarLeafReturnLocation(searchParams),
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find time event in day block #${params.id}!`,
    error: (params) =>
      `There was an error loading time event in day block #${params.id}! Please try again!`,
  },
);

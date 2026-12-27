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
import { Box, FormControl, InputLabel, OutlinedInput } from "@mui/material";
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
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import {
  isTimeEventInDayBlockEditable,
  parseTimeEventBufferMins,
  timeEventInDayBlockOwnerTheType,
  timeEventInDayBlockParamsToTimezone,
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
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionMultipleSpread,
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { TimeEventBuffersEditor } from "@jupiter/core/common/sub/time_events/component/buffers-editor";
import { TimeEventParamsSource } from "@jupiter/core/common/sub/time_events/component/params-source";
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
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import { DurationMinsSelect } from "@jupiter/core/common/component/duration-mins-select";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    userTimezone: z.string(),
    startDate: z.string(),
    startTimeInDay: z.string().optional(),
    durationMins: z.string().transform((v) => parseInt(v, 10)),
    bufferBeforeMins: z.string().optional(),
    bufferAfterMins: z.string().optional(),
  }),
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
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
          form,
          form.userTimezone,
        );
        await apiClient.timeEvents.timeEventInDayBlockUpdate({
          ref_id: id,
          start_date: {
            should_change: true,
            value: startDate,
          },
          start_time_in_day: {
            should_change: true,
            value: startTimeInDay ?? "",
          },
          duration_mins: {
            should_change: true,
            value: form.durationMins,
          },
          buffer_before_mins: {
            should_change: true,
            value: parseTimeEventBufferMins(form.bufferBeforeMins),
          },
          buffer_after_mins: {
            should_change: true,
            value: parseTimeEventBufferMins(form.bufferAfterMins),
          },
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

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

  const blockParamsInTz = timeEventInDayBlockParamsToTimezone(
    {
      startDate: loaderData.inDayBlock.start_date,
      startTimeInDay: loaderData.inDayBlock.start_time_in_day,
    },
    topLevelInfo.user.timezone,
  );
  const [startDate, setStartDate] = useState(blockParamsInTz.startDate);
  const [startTimeInDay, setStartTimeInDay] = useState(
    blockParamsInTz.startTimeInDay!,
  );
  const [durationMins, setDurationMins] = useState(
    loaderData.inDayBlock.duration_mins,
  );
  const [bufferBeforeMins, setBufferBeforeMins] = useState<number | null>(
    loaderData.inDayBlock.buffer_before_mins ?? null,
  );
  const [bufferAfterMins, setBufferAfterMins] = useState<number | null>(
    loaderData.inDayBlock.buffer_after_mins ?? null,
  );
  useEffect(() => {
    const blockParamsInTz = timeEventInDayBlockParamsToTimezone(
      {
        startDate: loaderData.inDayBlock.start_date,
        startTimeInDay: loaderData.inDayBlock.start_time_in_day,
      },
      topLevelInfo.user.timezone,
    );
    setStartDate(blockParamsInTz.startDate);
    setStartTimeInDay(blockParamsInTz.startTimeInDay!);
    setDurationMins(loaderData.inDayBlock.duration_mins);
    setBufferBeforeMins(loaderData.inDayBlock.buffer_before_mins ?? null);
    setBufferAfterMins(loaderData.inDayBlock.buffer_after_mins ?? null);
  }, [loaderData.inDayBlock, topLevelInfo.user.timezone]);

  // The slot the calendar was opened on wins over the block's own times,
  // once the block's have been put in place.
  const [debounceForeign, setDebounceForeign] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setDebounceForeign(true), 100);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    if (!debounceForeign) {
      return;
    }
    if (query.get("sourceStartDate") && query.get("sourceStartTimeInDay")) {
      setStartDate(query.get("sourceStartDate")!);
      setStartTimeInDay(query.get("sourceStartTimeInDay")!);
    }
    if (query.get("sourceDurationMins")) {
      setDurationMins(parseInt(query.get("sourceDurationMins")!, 10));
    }
  }, [query, debounceForeign]);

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
      <TimeEventParamsSource
        startDate={startDate}
        startTimeInDay={startTimeInDay}
        durationMins={durationMins}
      />
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="time-event-in-day-block-properties"
        title="Properties"
        actions={
          <SectionActions
            id="time-event-in-day-block-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled && corePropertyEditable}
            actions={[
              ActionMultipleSpread({
                actions: [
                  ActionSingle({
                    text: "Save",
                    value: "update",
                    highlight: true,
                  }),
                ],
              }),
            ]}
          />
        }
      >
        <Box sx={{ display: "flex", flexDirection: "row", gap: "0.25rem" }}>
          <input
            type="hidden"
            name="userTimezone"
            value={topLevelInfo.user.timezone}
          />
          <FormControl fullWidth>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              readOnly={true}
              defaultValue={name}
            />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>

          <TimeEventSourceLink timeEvent={loaderData.inDayBlock} />
        </Box>

        <FormControl fullWidth>
          <InputLabel
            htmlFor="startDate-input"
            id="startDate"
            shrink
            margin="dense"
          >
            Start Date
          </InputLabel>
          <OutlinedInput
            id="startDate-input"
            type="date"
            notched
            label="Start Date"
            name="startDate"
            readOnly={!(inputsEnabled && corePropertyEditable)}
            disabled={!(inputsEnabled && corePropertyEditable)}
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />

          <FieldError actionResult={actionData} fieldName="/start_date" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel
            htmlFor="startTimeInDay-input"
            id="startTimeInDay"
            shrink
            margin="dense"
          >
            Start Time
          </InputLabel>
          <OutlinedInput
            id="startTimeInDay-input"
            type="time"
            label="Start Time"
            name="startTimeInDay"
            readOnly={!(inputsEnabled && corePropertyEditable)}
            disabled={!(inputsEnabled && corePropertyEditable)}
            value={startTimeInDay}
            onChange={(e) => setStartTimeInDay(e.target.value)}
          />

          <FieldError
            actionResult={actionData}
            fieldName="/start_time_in_day"
          />
        </FormControl>

        <DurationMinsSelect
          name="durationMins"
          inputsEnabled={inputsEnabled && corePropertyEditable}
          value={durationMins}
          onChange={(mins) => setDurationMins(mins ?? 0)}
          actionData={actionData}
          fieldName="/duration_mins"
        />

        <TimeEventBuffersEditor
          inputsEnabled={inputsEnabled && corePropertyEditable}
          bufferBeforeMins={bufferBeforeMins}
          bufferAfterMins={bufferAfterMins}
          onBufferBeforeMinsChange={setBufferBeforeMins}
          onBufferAfterMinsChange={setBufferAfterMins}
          actionResult={actionData}
        />
      </SectionCard>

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

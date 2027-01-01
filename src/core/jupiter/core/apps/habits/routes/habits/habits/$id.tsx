import type {
  AspectSummary,
  ChapterSummary,
  Contact,
  GoalSummary,
  HabitStack,
  LifePlan,
  MilestoneSummary,
} from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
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
import { parseForm, parseParams, parseQuery } from "zodix";
import { DateTime } from "luxon";

import { InInitiativesSection } from "#/core/apps/initiatives/sub/measure/component/in-initiatives-section";
import { loadInitiativesForSubject } from "#/core/apps/initiatives/sub/measure/load-for-subject.server";
import { noErrorNoData, noErrorSomeData } from "#/core/infra/action-result";
import { useMarkInboxTask } from "#/core/common/sub/inbox_tasks/use-mark-inbox-task";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import {
  sortInboxTaskTimeEventsNaturally,
  timeEventInDayBlockToTimezone,
} from "#/core/common/sub/time_events/time-event";
import { TimeEventInDayBlockStack } from "#/core/common/sub/time_events/sub/in_day_block/component/stack";
import {
  sortInboxTasksNaturally,
  type InboxTaskParent,
} from "#/core/common/sub/inbox_tasks/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { HabitInlineEditor } from "#/core/apps/habits/component/inline-editor";
import { SyncSection } from "#/core/common/component/sync-section";
import {
  habitPutBackUpdateArgs,
  habitSyncChanges,
} from "#/core/apps/habits/sync-changes";
import type { HabitRow } from "#/core/apps/habits/inline-rows";
import {
  HabitRowFormSchema,
  SYNCED_HABIT_ROWS,
  habitRowUpdateArgs,
} from "#/core/apps/habits/inline-rows";
import { HabitStreakStats } from "#/core/apps/habits/component/habit-streak-stats";
import { HabitStreakCalendar } from "#/core/apps/habits/component/streak-calendar";
import { StreakInactivePeriodStack } from "#/core/apps/habits/sub/streak_inactive_period/component/stack";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  SectionActions,
  ActionSingle,
  NavSingle,
} from "#/core/infra/component/section-actions";
import { countSummary } from "#/core/infra/component/count-summary";
import { StrataSection } from "#/core/infra/component/strata-section";
import { TimePlanActivityList } from "#/core/apps/time_plans/sub/activity/component/list";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { basicShouldRevalidate } from "#/core/infra/should-revalidate";
import { newURLParams } from "#/core/infra/navigation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const QuerySchema = z.object({
  inboxTasksRetrieveOffset: z
    .string()
    .transform((s) => parseInt(s, 10))
    .optional(),
  viewOneIncludeStreakMarksEarliestDate: z.string().optional(),
  viewOneIncludeStreakMarksLatestDate: z.string().optional(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("gen"),
  }),
  z.object({
    intent: z.literal("put-back"),
  }),
  z.object({
    intent: z.literal("create-note"),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
  z.object({
    intent: z.literal("create-publish"),
    publishOwner: z.string(),
  }),
  z.object({
    intent: z.literal("activate-publish"),
    publishEntityRefId: z.string(),
  }),
  z.object({
    intent: z.literal("to-draft-publish"),
    publishEntityRefId: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Habit"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const query = parseQuery(request, QuerySchema); // Parse the query parameters

  let earliestDate = query.viewOneIncludeStreakMarksEarliestDate;
  const latestDate = query.viewOneIncludeStreakMarksLatestDate;
  if (earliestDate === undefined) {
    // The last day is left to the API, which knows the day it is for the
    // habit's owner. This server knows only its own.
    earliestDate = DateTime.now().minus({ days: 90 }).toISODate();
  }

  try {
    const summaryPromise = apiClient.application.getSummaries({
      include_workspace: true,
      include_life_plan: true,
      include_aspects: true,
      include_chapters: true,
      include_goals: true,
      include_milestones: true,
    });
    // Only this call depends on another one (the workspace's features), so it
    // chains off the summaries while everything else runs concurrently.
    const timePlanActivitiesPromise = summaryPromise.then(
      async (summaryResponse) => {
        if (
          !isWorkspaceFeatureAvailable(
            summaryResponse.workspace!,
            WorkspaceFeature.TIME_PLANS,
          )
        ) {
          return undefined;
        }
        const timePlanActivitiesResult =
          await apiClient.timePlans.timePlanActivityFindForTarget({
            allow_archived: true,
            target: `Habit:std:${id}`,
          });
        return timePlanActivitiesResult.entries;
      },
    );

    const [
      summaryResponse,
      allTags,
      allContacts,
      stacksResponse,
      result,
      timePlanActivities,
      initiatives,
    ] = await Promise.all([
      summaryPromise,
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
      apiClient.habits.habitStackFind({
        allow_archived: false,
        include_tags: false,
        include_notes: false,
        include_life_plan: false,
        include_habits: false,
      }),
      apiClient.habits.habitLoad({
        ref_id: id,
        allow_archived: true,
        inbox_task_retrieve_offset: query.inboxTasksRetrieveOffset, // Pass the offset to the API call
        include_streak_marks_earliest_date: earliestDate,
        include_streak_marks_latest_date: latestDate,
      }),
      timePlanActivitiesPromise,
      summaryPromise.then(({ workspace }) =>
        loadInitiativesForSubject(apiClient, workspace!, {
          tag: NamedEntityTag.HABIT,
          refId: id,
        }),
      ),
    ]);

    return {
      habit: result.habit,
      tags: result.tags,
      note: result.note,
      streak: result.streak,
      streakMarks: result.streak_marks,
      streakMarkEarliestDate: result.streak_mark_earliest_date,
      streakMarkLatestDate: result.streak_mark_latest_date,
      streakInactivePeriods: result.streak_inactive_periods,
      aspect: result.aspect,
      chapter: result.chapter,
      goal: result.goal,
      inboxTasks: result.inbox_tasks,
      inboxTasksTotalCnt: result.inbox_tasks_total_cnt,
      inboxTasksPageSize: result.inbox_tasks_page_size,
      lifePlan: summaryResponse.life_plan as LifePlan | null,
      allAspects: summaryResponse.aspects as Array<AspectSummary> | null,
      allChapters: summaryResponse.chapters as Array<ChapterSummary> | null,
      allGoals: summaryResponse.goals as Array<GoalSummary> | null,
      allMilestones:
        summaryResponse.milestones as Array<MilestoneSummary> | null,
      allTags: allTags.tags,
      contacts: result.contacts,
      location: result.location ?? null,
      allContacts: allContacts.contacts as Array<Contact>,
      allStacks: mergeCurrentStack(
        stacksResponse.entries.map((entry) => entry.habit_stack),
        result.stack ?? null,
      ),
      timeEventBlocks: result.time_event_blocks,
      publishEntity: result.publish_entity ?? null,
      owner: result.owner,
      accessStatus: result.access_status ?? null,
      initiatives,
      timePlanActivities,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, the
  // habit's tasks are left for a sync, and the page stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, HabitRowFormSchema);
      const result = await apiClient.habits.habitUpdate(
        habitRowUpdateArgs(id, row),
      );
      return noErrorSomeData({ updated_habit: result.updated_habit });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "gen": {
        await apiClient.habits.habitRegen({
          ref_id: id,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "put-back": {
        // What the habit's tasks were made from: it is in sync once more.
        const { habit } = await apiClient.habits.habitLoad({
          ref_id: id,
          allow_archived: false,
        });
        await apiClient.habits.habitUpdate(habitPutBackUpdateArgs(habit));

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.HABIT, id),
          content: [],
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "archive": {
        await apiClient.habits.habitArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/habits/habits`);
      }

      case "remove": {
        await apiClient.habits.habitRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/habits/habits`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        // Stays on the page: the layout in its URL is left as it is.
        return noErrorNoData();
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// A row of the inline editor already shows what it saved. One the habit's
// tasks don't copy is not loaded again after (ADR 0029). One they do is, so
// the Sync section can say the habit is waiting to be synced.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (args.formData?.get("intent") === "row") {
    const row = args.formData.get("row") as HabitRow | null;
    if (row === null || !SYNCED_HABIT_ROWS.has(row)) {
      return false;
    }
  }
  return basicShouldRevalidate(args);
};

export default function Habit() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const topLevelInfo = useContext(TopLevelInfoContext);
  const streakSearch = query.toString();
  const habitRefId = loaderData.habit.ref_id;

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.habit.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const sortedInboxTasks = sortInboxTasksNaturally(loaderData.inboxTasks, {
    dueDateAscending: false,
  });
  const moreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  for (const it of loaderData.inboxTasks) {
    moreInfoByRefId[it.ref_id] = {
      habit: loaderData.habit,
      habitStack: loaderData.allStacks.find(
        (stack) => stack.ref_id === loaderData.habit.stack_ref_id,
      ),
      owner: loaderData.owner,
      accessStatus: loaderData.accessStatus ?? undefined,
      location: loaderData.location ?? undefined,
    };
  }

  const timeEventEntries = loaderData.timeEventBlocks.map((block) => ({
    time_event_in_tz: timeEventInDayBlockToTimezone(
      block,
      topLevelInfo.user.timezone,
    ),
    entry: {
      habit: loaderData.habit,
      time_events: [block],
    },
  }));
  const sortedTimeEventEntries =
    sortInboxTaskTimeEventsNaturally(timeEventEntries);

  const markCard = useMarkInboxTask();

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="habit"
      key={`habit-${loaderData.habit.ref_id}`}
      entityType={NamedEntityTag.HABIT}
      entityRefId={loaderData.habit.ref_id}
      fakeKey={`habit-${loaderData.habit.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.habit.archived}
      returnLocation="/app/workspace/apps/habits/habits"
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <NestingAwareBlock>
        <GlobalError actionResult={actionData} />
        <HabitInlineEditor
          action={`/app/workspace/apps/habits/habits/${loaderData.habit.ref_id}`}
          topLevelInfo={topLevelInfo}
          lifePlan={loaderData.lifePlan}
          allAspects={loaderData.allAspects ?? []}
          allChapters={loaderData.allChapters ?? []}
          allGoals={loaderData.allGoals ?? []}
          allMilestones={loaderData.allMilestones ?? []}
          allTags={loaderData.allTags}
          tags={loaderData.tags}
          allContacts={loaderData.allContacts}
          contacts={loaderData.contacts}
          location={loaderData.location}
          inputsEnabled={inputsEnabled}
          entityOwner={loaderData.owner}
          habit={loaderData.habit}
          allStacks={loaderData.allStacks}
          aspect={loaderData.aspect}
          chapter={loaderData.chapter}
          goal={loaderData.goal}
        />

        <SyncSection
          kind="habit"
          noun="habit"
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          pendingSince={loaderData.habit.sync_pending_since ?? null}
          changes={habitSyncChanges(loaderData.habit)}
        />

        <InInitiativesSection
          id="habit-initiatives"
          subject={{
            tag: NamedEntityTag.HABIT,
            refId: loaderData.habit.ref_id,
          }}
          entries={loaderData.initiatives}
          canAdd={!loaderData.habit.archived}
        />

        <StrataSection
          id="habit-streak"
          title="Streak"
          summary={
            loaderData.streakInactivePeriods.length === 0
              ? undefined
              : countSummary(
                  loaderData.streakInactivePeriods.length,
                  "inactive range",
                  "inactive ranges",
                )
          }
          actions={
            <SectionActions
              id="habit-streak"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                NavSingle({
                  text: "Reset Streak",
                  link: `/app/workspace/apps/habits/habits/${habitRefId}/streak-inactive-periods/reset${streakSearch === "" ? "" : `?${streakSearch}`}`,
                }),
                NavSingle({
                  text: "Mark Range Inactive",
                  link: `/app/workspace/apps/habits/habits/${habitRefId}/streak-inactive-periods/new${streakSearch === "" ? "" : `?${streakSearch}`}`,
                }),
              ]}
            />
          }
        >
          <HabitStreakStats
            streak={loaderData.streak}
            today={topLevelInfo.today}
          />
          <HabitStreakCalendar
            earliestDate={loaderData.streakMarkEarliestDate}
            latestDate={loaderData.streakMarkLatestDate}
            currentToday={topLevelInfo.today}
            habit={loaderData.habit}
            streakMarks={loaderData.streakMarks}
            inactivePeriods={loaderData.streakInactivePeriods}
            showNav
            getNavUrl={(earliestDate, latestDate) =>
              `/app/workspace/apps/habits/habits/${loaderData.habit.ref_id}?${newURLParams(
                query,
                "viewOneIncludeStreakMarksEarliestDate",
                earliestDate,
                "viewOneIncludeStreakMarksLatestDate",
                latestDate,
              )}`
            }
          />
          <StreakInactivePeriodStack
            habitRefId={habitRefId}
            periods={loaderData.streakInactivePeriods}
            search={streakSearch}
          />
        </StrataSection>

        <StrataSection
          id="habit-note-section"
          items={loaderData.note ? 1 : 0}
          title="Note"
          summary={loaderData.note ? "written" : "none yet"}
          actions={
            loaderData.note !== null ? undefined : (
              <SectionActions
                id="habit-note"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  ActionSingle({
                    text: "Create Note",
                    value: "create-note",
                    highlight: false,
                  }),
                ]}
              />
            )
          }
        >
          {loaderData.note && (
            <>
              <EntityNoteEditor
                initialNote={loaderData.note}
                inputsEnabled={inputsEnabled}
              />
            </>
          )}
        </StrataSection>

        {isWorkspaceFeatureAvailable(
          topLevelInfo.workspace,
          WorkspaceFeature.SCHEDULE,
        ) && (
          <TimeEventInDayBlockStack
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            title="Time Events"
            createLocation={`/app/workspace/calendar/time-event/in-day-block/new-for-habit?habitRefId=${loaderData.habit.ref_id}`}
            entries={sortedTimeEventEntries}
          />
        )}

        {isWorkspaceFeatureAvailable(
          topLevelInfo.workspace,
          WorkspaceFeature.TIME_PLANS,
        ) &&
          loaderData.timePlanActivities && (
            <StrataSection
              id="habit-time-plans"
              items={loaderData.timePlanActivities.length}
              title="Time Plans"
              summary={countSummary(
                loaderData.timePlanActivities.length,
                "activity",
                "activities",
              )}
              actions={
                <SectionActions
                  id="habit-time-plans-actions"
                  topLevelInfo={topLevelInfo}
                  inputsEnabled={inputsEnabled}
                  actions={[
                    NavSingle({
                      text: "Add",
                      highlight: false,
                      link: `/app/workspace/apps/time-plans/add-habit-to-plans?habitRefId=${loaderData.habit.ref_id}`,
                    }),
                  ]}
                />
              }
            >
              <TimePlanActivityList
                topLevelInfo={topLevelInfo}
                activities={loaderData.timePlanActivities.map(
                  (entry) => entry.time_plan_activity,
                )}
                timePlansByRefId={
                  new Map(
                    loaderData.timePlanActivities.map((entry) => [
                      entry.time_plan.ref_id,
                      entry.time_plan,
                    ]),
                  )
                }
                inboxTasksByRefId={new Map()}
                bigPlansByRefId={new Map()}
                todoTasksByRefId={new Map()}
                habitsByRefId={
                  new Map([[loaderData.habit.ref_id, loaderData.habit]])
                }
                choresByRefId={new Map()}
                activityDoneness={{}}
                timeEventsByRefId={new Map()}
                fullInfo={false}
                showTimePlanName={true}
              />
            </StrataSection>
          )}

        <StrataSection
          id="habit-inbox-tasks"
          items={loaderData.inboxTasksTotalCnt}
          title="Inbox Tasks"
          summary={countSummary(loaderData.inboxTasksTotalCnt, "task", "tasks")}
        >
          {sortedInboxTasks.length > 0 && (
            <InboxTaskStack
              topLevelInfo={topLevelInfo}
              showOptions={{
                showStatus: true,
                showDueDate: true,
                showHandleMarkDone: inputsEnabled,
                showHandleMarkNotDone: inputsEnabled,
              }}
              inboxTasks={sortedInboxTasks}
              moreInfoByRefId={moreInfoByRefId}
              withPages={{
                retrieveOffsetParamName: "inboxTasksRetrieveOffset",
                totalCnt: loaderData.inboxTasksTotalCnt,
                pageSize: loaderData.inboxTasksPageSize,
              }}
              onCardMarkDone={
                inputsEnabled
                  ? (it) => markCard(it, InboxTaskStatus.DONE)
                  : undefined
              }
              onCardMarkNotDone={
                inputsEnabled
                  ? (it) => markCard(it, InboxTaskStatus.NOT_DONE)
                  : undefined
              }
            />
          )}
        </StrataSection>
      </NestingAwareBlock>
      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/habits/habits",
  ParamsSchema,
  {
    notFound: (params) => `Could not find habit with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading habit with ID ${params.id}! Please try again!`,
  },
);

function mergeCurrentStack(
  stacks: HabitStack[],
  current: HabitStack | null,
): HabitStack[] {
  if (current === null) {
    return stacks;
  }
  if (stacks.some((stack) => stack.ref_id === current.ref_id)) {
    return stacks;
  }
  return [...stacks, current];
}

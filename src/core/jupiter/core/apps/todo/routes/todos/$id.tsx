import type {
  ChapterSummary,
  Contact,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
  AspectSummary,
  Tag,
  Workspace,
} from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { data, redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { saveScoreAction } from "#/core/gamification/scores.server";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import {
  sortInboxTaskTimeEventsNaturally,
  timeEventInDayBlockToTimezone,
} from "#/core/common/sub/time_events/time-event";
import { TimeEventInDayBlockStack } from "#/core/common/sub/time_events/sub/in_day_block/component/stack";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TimePlanActivityList } from "#/core/apps/time_plans/sub/activity/component/list";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { TodoTaskInlineEditor } from "#/core/apps/todo/components/inline-editor";
import {
  TodoTaskRowFormSchema,
  todoTaskRowUpdateArgs,
} from "#/core/apps/todo/inline-rows";
import { noErrorSomeData } from "#/core/infra/action-result";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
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
  label: strataEntityLabel("Todo"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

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
    const timePlanEntriesPromise = summaryPromise.then(
      async (summaryResponse) => {
        const workspace = summaryResponse.workspace as Workspace;
        if (
          !isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.TIME_PLANS)
        ) {
          return undefined;
        }
        const timePlanActivitiesResult =
          await apiClient.timePlans.timePlanActivityFindForTarget({
            allow_archived: true,
            target: `TodoTask:std:${id}`,
          });
        return timePlanActivitiesResult.entries;
      },
    );

    const [summaryResponse, allTags, allContacts, result, timePlanEntries] =
      await Promise.all([
        summaryPromise,
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        apiClient.contacts.contactFind({
          allow_archived: false,
        }),
        apiClient.todo.todoTaskLoad({
          ref_id: id,
          allow_archived: true,
        }),
        timePlanEntriesPromise,
      ]);

    return {
      todoTask: result.todo_task,
      inboxTask: result.inbox_task,
      note: result.note,
      publishEntity: result.publish_entity,
      aspect: result.aspect,
      chapter: result.chapter,
      goal: result.goal,
      owner: result.owner,
      accessStatus: result.access_status ?? null,
      tags: result.tags ?? [],
      contacts: result.contacts,
      location: result.location ?? null,
      timeEventBlocks: result.time_event_blocks,
      lifePlan: summaryResponse.life_plan as LifePlan | null,
      allAspects: summaryResponse.aspects as Array<AspectSummary> | null,
      allChapters: summaryResponse.chapters as Array<ChapterSummary> | null,
      allGoals: summaryResponse.goals as Array<GoalSummary> | null,
      allMilestones:
        summaryResponse.milestones as Array<MilestoneSummary> | null,
      allTags: allTags.tags as Array<Tag>,
      allContacts: allContacts.contacts as Array<Contact>,
      timePlanActivities: timePlanEntries,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, and the
  // page stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, TodoTaskRowFormSchema);
      const result = await apiClient.todo.todoTaskUpdate(
        todoTaskRowUpdateArgs(id, row),
      );
      const payload = noErrorSomeData({
        updated_todo_task: result.updated_todo_task,
        updated_inbox_task: result.updated_inbox_task,
      });
      if (result.record_score_result || result.record_streak_result) {
        return data(payload, {
          headers: {
            "Set-Cookie": await saveScoreAction(
              result.record_score_result,
              result.record_streak_result,
            ),
          },
        });
      }
      return payload;
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.TODO_TASK, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/todos/${id}`);
      }

      case "archive": {
        await apiClient.todo.todoTaskArchive({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/todos`);
      }

      case "remove": {
        await apiClient.todo.todoTaskRemove({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/todos`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(`/app/workspace/apps/todos/${id}`);
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/todos/${id}`);
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/todos/${id}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// A row of the inline editor already shows what it saved, so the todo is not
// loaded again after one (ADR 0029): it is the slow part of a save. The pages
// around it, the list among them, are.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (args.formData?.get("intent") === "row") {
    return false;
  }
  return standardShouldRevalidate(args);
};

export default function TodoTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.todoTask.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const timeEventEntries = loaderData.timeEventBlocks.map((block) => ({
    time_event_in_tz: timeEventInDayBlockToTimezone(
      block,
      topLevelInfo.user.timezone,
    ),
    entry: {
      todo_task: loaderData.todoTask,
      inbox_task: loaderData.inboxTask,
      time_events: [block],
    },
  }));
  const sortedTimeEventEntries =
    sortInboxTaskTimeEventsNaturally(timeEventEntries);

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="todo"
      key={`todo-task-${loaderData.todoTask.ref_id}`}
      entityType={NamedEntityTag.TODO_TASK}
      entityRefId={loaderData.todoTask.ref_id}
      fakeKey={`todo-task-${loaderData.todoTask.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.todoTask.archived}
      returnLocation="/app/workspace/apps/todos"
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <TodoTaskInlineEditor
        action={`/app/workspace/apps/todos/${loaderData.todoTask.ref_id}`}
        topLevelInfo={topLevelInfo}
        lifePlan={loaderData.lifePlan}
        allAspects={loaderData.allAspects ?? []}
        allChapters={loaderData.allChapters ?? []}
        allGoals={loaderData.allGoals ?? []}
        allMilestones={loaderData.allMilestones ?? []}
        aspect={loaderData.aspect}
        chapter={loaderData.chapter}
        goal={loaderData.goal}
        allTags={loaderData.allTags}
        tags={loaderData.tags}
        allContacts={loaderData.allContacts}
        contacts={loaderData.contacts}
        location={loaderData.location}
        inputsEnabled={inputsEnabled}
        entityOwner={loaderData.owner}
        todoTask={loaderData.todoTask}
        inboxTask={loaderData.inboxTask}
      />

      <StrataSection
        id="todo-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="todo-create-note"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  id: "todo-create-note",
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
          <EntityNoteEditor
            initialNote={loaderData.note}
            inputsEnabled={inputsEnabled}
          />
        )}
      </StrataSection>

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.TIME_PLANS,
      ) &&
        loaderData.timePlanActivities && (
          <StrataSection
            items={loaderData.timePlanActivities.length}
            id="todo-time-plans"
            title="Time Plans"
            actions={
              <SectionActions
                id="todo-time-plans-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  NavSingle({
                    text: "Add",
                    highlight: false,
                    link: `/app/workspace/apps/time-plans/add-todo-to-plans?todoTaskRefId=${loaderData.todoTask.ref_id}`,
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
              inboxTasksByRefId={
                new Map([[loaderData.inboxTask.ref_id, loaderData.inboxTask]])
              }
              bigPlansByRefId={new Map()}
              todoTasksByRefId={
                new Map([[loaderData.todoTask.ref_id, loaderData.todoTask]])
              }
              habitsByRefId={new Map()}
              choresByRefId={new Map()}
              activityDoneness={{}}
              timeEventsByRefId={new Map()}
              fullInfo={false}
              showTimePlanName={true}
            />
          </StrataSection>
        )}

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.SCHEDULE,
      ) && (
        <TimeEventInDayBlockStack
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          title="Time Events"
          createLocation={`/app/workspace/calendar/time-event/in-day-block/new-for-todo-task?todoTaskRefId=${loaderData.todoTask.ref_id}`}
          entries={sortedTimeEventEntries}
        />
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/todos",
  ParamsSchema,
  {
    notFound: (params) => `Could not find todo task #${params.id}!`,
    error: (params) =>
      `There was an error loading todo task #${params.id}! Please try again!`,
  },
);

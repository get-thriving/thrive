import type {
  BigPlan,
  TimeEventInDayBlock,
  TimePlan,
  Workspace,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import {
  data,
  redirect,
  type ActionFunctionArgs,
  type LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { isWorkspaceFeatureAvailable } from "@jupiter/core/workspaces/root";
import { isInboxTaskCoreFieldEditable } from "#/core/common/sub/inbox_tasks/root";
import { SyncBanner } from "#/core/common/component/sync-banner";
import { parentLinkNamespaceFromEntityLinkWire } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { InboxTaskInlineEditor } from "@jupiter/core/common/sub/inbox_tasks/component/inline-editor";
import {
  InboxTaskRowFormSchema,
  inboxTaskRowUpdateArgs,
} from "@jupiter/core/common/sub/inbox_tasks/inline-rows";
import { noErrorSomeData } from "@jupiter/core/infra/action-result";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { countSummary } from "@jupiter/core/infra/component/count-summary";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { TimePlanActivityList } from "@jupiter/core/apps/time_plans/sub/activity/component/list";
import { saveScoreAction } from "@jupiter/core/gamification/scores.server";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import {
  SectionActions,
  NavSingle,
} from "@jupiter/core/infra/component/section-actions";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { entityOwnedByCurrentUser } from "#/core/common/sub/access/access-level";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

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
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Inbox task"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const summaryPromise = apiClient.application.getSummaries({
      allow_archived: false,
      include_workspace: true,
    });
    // The time plan activities lookup depends on the workspace's features, so
    // it chains off the summaries while the inbox task load runs concurrently.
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
            target: `InboxTask:std:${id}`,
          });
        return timePlanActivitiesResult.entries;
      },
    );

    const [result, timePlanEntries] = await Promise.all([
      apiClient.inboxTasks.inboxTaskLoad({
        ref_id: id,
        allow_archived: true,
      }),
      timePlanEntriesPromise,
    ]);

    return {
      info: result,
      timePlanEntries: timePlanEntries,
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
      const row = await parseForm(request, InboxTaskRowFormSchema);
      const result = await apiClient.inboxTasks.inboxTaskUpdate(
        inboxTaskRowUpdateArgs(id, row),
      );
      const payload = noErrorSomeData({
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
      case "archive": {
        await apiClient.inboxTasks.inboxTaskArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/inbox-tasks`);
      }

      case "remove": {
        await apiClient.inboxTasks.inboxTaskRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/inbox-tasks`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  // A row shows what it saved: the page need not load again.
  if (args.formData?.get("intent") === "row") {
    return false;
  }
  return standardShouldRevalidate(args);
};

export default function InboxTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const topLevelInfo = useContext(TopLevelInfoContext);
  const info = loaderData.info;
  const inboxTask = loaderData.info.inbox_task;

  const ownedByCurrentUser = entityOwnedByCurrentUser(
    info.owner?.ref_id,
    topLevelInfo.user.ref_id,
  );
  const inputsEnabled =
    navigation.state === "idle" && !inboxTask.archived && ownedByCurrentUser;

  const corePropertyEditable = isInboxTaskCoreFieldEditable(
    parentLinkNamespaceFromEntityLinkWire(inboxTask.owner),
  );

  const inboxTasksByRefId = new Map();
  inboxTasksByRefId.set(
    loaderData.info.inbox_task.ref_id,
    loaderData.info.inbox_task,
  );

  const timePlanActivities = loaderData.timePlanEntries?.map(
    (entry) => entry.time_plan_activity,
  );
  const timePlansByRefId = new Map<string, TimePlan>();
  if (loaderData.timePlanEntries) {
    for (const entry of loaderData.timePlanEntries) {
      timePlansByRefId.set(entry.time_plan.ref_id, entry.time_plan);
    }
  }

  const emptyBigPlansByRefId = new Map<string, BigPlan>();
  const emptyTimeEventsByRefId = new Map<string, Array<TimeEventInDayBlock>>();

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="inbox-task"
      key={`inbox-task-${inboxTask.ref_id}`}
      fakeKey={`inbox-task-${inboxTask.ref_id}`}
      showArchiveAndRemoveButton={ownedByCurrentUser}
      inputsEnabled={inputsEnabled}
      entityArchived={inboxTask.archived}
      entityNotEditable={!corePropertyEditable || !ownedByCurrentUser}
      returnLocation="/app/workspace/core/inbox-tasks"
    >
      <GlobalError actionResult={actionData} />
      <SyncBanner
        kind="habit"
        noun="habit"
        to={(refId) => `/app/workspace/apps/habits/habits/${refId}`}
        entity={info.habit}
      />
      <SyncBanner
        kind="chore"
        noun="chore"
        to={(refId) => `/app/workspace/apps/chores/chores/${refId}`}
        entity={info.chore}
      />
      <SyncBanner
        kind="metric"
        noun="metric"
        to={(refId) => `/app/workspace/apps/metrics/${refId}/details`}
        entity={info.metric}
      />
      <SyncBanner
        kind="person"
        noun="person"
        to={(refId) => `/app/workspace/apps/prm/persons/${refId}`}
        // Its own name is its contact's; the task has the one it was made with.
        entity={
          info.person && { ...info.person, name: info.person.synced.name }
        }
      />
      <SyncBanner
        kind="occasion"
        noun="occasion"
        to={(refId) =>
          `/app/workspace/apps/prm/persons/${info.occasion?.person_ref_id}/occasions/${refId}`
        }
        entity={info.occasion}
      />
      <InboxTaskInlineEditor
        action={`/app/workspace/core/inbox-tasks/${inboxTask.ref_id}`}
        topLevelInfo={topLevelInfo}
        inputsEnabled={inputsEnabled}
        inboxTask={inboxTask}
        inboxTaskInfo={info}
      />

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.TIME_PLANS,
      ) &&
        timePlanActivities && (
          <StrataSection
            id="inbox-task-time-plans"
            items={timePlanActivities.length}
            title="Time Plans"
            summary={countSummary(
              timePlanActivities.length,
              "activity",
              "activities",
            )}
            actions={
              <SectionActions
                id="inbox-task-time-plans-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  NavSingle({
                    text: "Add",
                    highlight: false,
                    link: `/app/workspace/apps/time-plans/add-inbox-task-to-plans?inboxTaskRefId=${loaderData.info.inbox_task.ref_id}`,
                  }),
                ]}
              />
            }
          >
            <TimePlanActivityList
              topLevelInfo={topLevelInfo}
              activities={timePlanActivities}
              timePlansByRefId={timePlansByRefId}
              inboxTasksByRefId={inboxTasksByRefId}
              bigPlansByRefId={emptyBigPlansByRefId}
              todoTasksByRefId={new Map()}
              habitsByRefId={new Map()}
              choresByRefId={new Map()}
              activityDoneness={{}}
              timeEventsByRefId={emptyTimeEventsByRefId}
              fullInfo={false}
              showTimePlanName={true}
            />
          </StrataSection>
        )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/core/inbox-tasks",
  ParamsSchema,
  {
    notFound: (params) => `Could not find inbox task #${params.id}!`,
    error: (params) =>
      `There was an error loading inbox task #${params.id}! Please try again!`,
  },
);

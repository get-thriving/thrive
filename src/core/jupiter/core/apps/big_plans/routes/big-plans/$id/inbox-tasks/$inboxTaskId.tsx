import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { data, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { InboxTaskInlineEditor } from "#/core/common/sub/inbox_tasks/component/inline-editor";
import {
  InboxTaskRowFormSchema,
  inboxTaskRowUpdateArgs,
} from "#/core/common/sub/inbox_tasks/inline-rows";
import { saveScoreAction } from "#/core/gamification/scores.server";
import { noErrorSomeData } from "#/core/infra/action-result";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import {
  isRowSavedOn,
  standardShouldRevalidate,
} from "#/core/infra/should-revalidate";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

const ParamsSchema = z.object({
  id: z.string(),
  inboxTaskId: z.string(),
});

const taskPath = (bigPlanId: string, inboxTaskId: string) =>
  `/app/workspace/apps/big-plans/${bigPlanId}/inbox-tasks/${inboxTaskId}`;

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: strataEntityLabel("Inbox task"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id: bigPlanId, inboxTaskId } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.inboxTasks.inboxTaskLoad({
      ref_id: inboxTaskId,
      allow_archived: true,
    });

    return {
      bigPlanId: bigPlanId,
      info: result,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

/** One row of the inline editor (ADR 0029): only its fields change. */
export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { inboxTaskId } = parseParams(params, ParamsSchema);

  try {
    const row = await parseForm(request, InboxTaskRowFormSchema);
    const result = await apiClient.inboxTasks.inboxTaskUpdate(
      inboxTaskRowUpdateArgs(inboxTaskId, row),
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

// A row shows what it saved; the big plan above lists the task again.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (
    isRowSavedOn(
      args,
      taskPath(args.currentParams.id!, args.currentParams.inboxTaskId!),
    )
  ) {
    return false;
  }
  return standardShouldRevalidate(args);
};

export default function BigPlanInboxTaskEdit() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inboxTask = loaderData.info.inbox_task;
  const inputsEnabled = navigation.state === "idle" && !inboxTask.archived;

  return (
    <EntityPanel
      kind="leaflet"
      key={`big-plan-inbox-task-${inboxTask.ref_id}`}
      fakeKey={`big-plan-inbox-task-${inboxTask.ref_id}`}
      returnLocation={`/app/workspace/apps/big-plans/${loaderData.bigPlanId}`}
      inputsEnabled={inputsEnabled}
      entityArchived={inboxTask.archived}
    >
      <GlobalError actionResult={actionData} />
      <InboxTaskInlineEditor
        action={taskPath(loaderData.bigPlanId, inboxTask.ref_id)}
        title="Inbox Task Properties"
        topLevelInfo={topLevelInfo}
        inputsEnabled={inputsEnabled}
        inboxTask={inboxTask}
        inboxTaskInfo={loaderData.info}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../..", ParamsSchema, {
  notFound: (params) => `Could not find inbox task #${params.inboxTaskId}!`,
  error: (params) =>
    `There was an error loading inbox task #${params.inboxTaskId}! Please try again!`,
});

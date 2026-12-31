import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseQuery } from "zodix";

import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { AddToPlansPanel } from "#/core/apps/time_plans/component/add-to-plans-panel";
import { handleActionApiError } from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const QuerySchema = z.object({
  inboxTaskRefId: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("add"),
    targetTimePlanRefIds: z
      .string()
      .transform((s) => (s === "" ? [] : s.split(","))),
    kind: z.nativeEnum(TimePlanActivityKind),
    feasability: z.nativeEnum(TimePlanActivityFeasability),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: "Add inbox task to plans",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);

  const [inboxTaskResult, timePlansResult, timePlanActivitiesResult] =
    await Promise.all([
      apiClient.inboxTasks.inboxTaskLoad({
        ref_id: query.inboxTaskRefId,
        allow_archived: false,
      }),
      apiClient.timePlans.timePlanFind({
        allow_archived: false,
        include_tags: false,
        include_notes: false,
        include_planning_tasks: false,
        include_life_plan_ref_ids: false,
      }),
      apiClient.timePlans.timePlanActivityFindForTarget({
        allow_archived: false,
        target: `InboxTask:std:${query.inboxTaskRefId}`,
      }),
    ]);

  return {
    inboxTask: inboxTaskResult.inbox_task,
    timePlans: timePlansResult.entries,
    timePlanActivities: timePlanActivitiesResult.entries,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "add": {
        await apiClient.timePlans.timePlanAssociateInboxTaskWithPlan({
          inbox_task_ref_id: query.inboxTaskRefId,
          time_plan_ref_ids: form.targetTimePlanRefIds,
          kind: form.kind,
          feasability: form.feasability,
        });

        return redirect(
          `/app/workspace/core/inbox-tasks/${query.inboxTaskRefId}`,
        );
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function AddInboxTaskToPlans() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const [searchParams] = useSearchParams();

  return (
    <AddToPlansPanel
      id="add-inbox-task-to-plans"
      targetRefId={searchParams.get("inboxTaskRefId")}
      returnLocation={`/app/workspace/core/inbox-tasks/${searchParams.get("inboxTaskRefId")}`}
      inputsEnabled={navigation.state === "idle"}
      actionData={actionData}
      timePlans={loaderData.timePlans}
      timePlanActivities={loaderData.timePlanActivities}
    />
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params, searchParams) =>
    `/app/workspace/core/inbox-tasks/${searchParams.get("inboxTaskRefId")}`,
  ParamsSchema,
  {
    error: () =>
      `There was an error adding the inbox task to time plans! Please try again!`,
  },
);

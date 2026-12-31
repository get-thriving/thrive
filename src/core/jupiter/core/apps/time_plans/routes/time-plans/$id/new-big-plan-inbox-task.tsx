import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useSearchParams } from "react-router";
import { z } from "zod";
import { parseParams, parseQuery } from "zodix";

import { BigPlanInboxTaskCreateForm } from "#/core/apps/big_plans/component/inbox-task-create-form";
import { CreateInPlanPanel } from "#/core/apps/time_plans/component/create-in-plan-panel";
import { CREATE_BIG_PLAN_INBOX_TASK } from "#/core/apps/time_plans/store/mutations/create-entities";
import { withTimePlanView } from "#/core/apps/time_plans/view-mode";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { handleLoaderApiError } from "#/core/infra/errors.server";

const ParamsSchema = z.object({
  id: z.string(),
});

const QuerySchema = z.object({
  bigPlanRefId: z.string(),
  // The big plan's activity, which the panel goes back to.
  parentActivityRefId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New big plan inbox task",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const query = parseQuery(request, QuerySchema);
  try {
    const [timePlanResult, bigPlanResult] = await Promise.all([
      apiClient.timePlans.timePlanLoad({
        allow_archived: false,
        ref_id: id,
        include_targets: false,
        include_completed_nontarget: false,
        include_other_time_plans: false,
      }),
      apiClient.bigPlans.bigPlanLoad({
        allow_archived: false,
        ref_id: query.bigPlanRefId,
      }),
    ]);

    return {
      bigPlan: bigPlanResult.big_plan,
      timePlan: timePlanResult.time_plan,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

// A new inbox task for a big plan, made from the big plan's activity in the
// time plan view, as a leaf of the plan: making it doesn't reload the plan, and
// it goes back to the big plan's activity.
export default function TimePlanNewBigPlanInboxTask() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const [query] = useSearchParams();

  return (
    <CreateInPlanPanel
      page="new-big-plan-inbox-task"
      mutation={CREATE_BIG_PLAN_INBOX_TASK}
      extraFields={{ bigPlanRefId: loaderData.bigPlan.ref_id }}
      parentActivityRefId={query.get("parentActivityRefId") ?? undefined}
    >
      {(form) => <BigPlanInboxTaskCreateForm {...loaderData} {...form} />}
    </CreateInPlanPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params, searchParams) =>
    withTimePlanView(
      `/app/workspace/apps/time-plans/${params.id}`,
      searchParams,
    ),
  ParamsSchema,
  {
    error: () =>
      `There was an error creating the inbox task! Please try again!`,
  },
);

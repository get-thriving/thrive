import type {
  AspectSummary,
  ChapterSummary,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
  BigPlanSummary,
} from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";

import { BigPlanCreateForm } from "#/core/apps/big_plans/component/create-form";
import { CreateInPlanPanel } from "#/core/apps/time_plans/component/create-in-plan-panel";
import { CREATE_BIG_PLAN } from "#/core/apps/time_plans/store/mutations/create-entities";
import { withTimePlanView } from "#/core/apps/time_plans/view-mode";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New big plan",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const [timePlanResult, summaries] = await Promise.all([
    apiClient.timePlans.timePlanLoad({
      allow_archived: false,
      ref_id: id,
      include_targets: false,
      include_completed_nontarget: false,
      include_other_time_plans: false,
    }),
    apiClient.application.getSummaries({
      include_life_plan: true,
      include_aspects: true,
      include_chapters: true,
      include_goals: true,
      include_milestones: true,
      include_big_plans: true,
    }),
  ]);

  return {
    rootAspect: summaries.root_aspect as AspectSummary | null,
    lifePlan: summaries.life_plan as LifePlan | null,
    allAspects: summaries.aspects as Array<AspectSummary> | null,
    allChapters: summaries.chapters as Array<ChapterSummary> | null,
    allGoals: summaries.goals as Array<GoalSummary> | null,
    allMilestones: summaries.milestones as Array<MilestoneSummary> | null,
    allBigPlans: summaries.big_plans as Array<BigPlanSummary> | null,
    timePlan: timePlanResult.time_plan,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

// A new big plan made from the time plan view, as a leaf of the plan rather than
// a trip to its app: making it doesn't reload the plan.
export default function TimePlanNewBigPlan() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <CreateInPlanPanel page="new-big-plan" mutation={CREATE_BIG_PLAN}>
      {(form) => <BigPlanCreateForm {...loaderData} {...form} />}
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
    error: () => `There was an error creating the big plan! Please try again!`,
  },
);

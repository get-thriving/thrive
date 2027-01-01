import type {
  AspectSummary,
  ChapterSummary,
  GoalSummary,
  LifePlan,
  MilestoneSummary,
} from "@jupiter/webapi-client";
import { useContext } from "react";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";

import { InitiativeCreateForm } from "#/core/apps/initiatives/component/create-form";
import {
  InitiativeCreateFormSchema,
  initiativeCreateArgs,
} from "#/core/apps/initiatives/create-form";
import {
  initiativePlaceOf,
  madeInitiativeLocation,
} from "#/core/apps/initiatives/new-initiative";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  createAnotherLocation,
  isCreateAndAnother,
} from "#/core/infra/create-and-another";
import { handleActionApiError } from "#/core/infra/errors.server";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

const ParamsSchema = z.object({});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New initiative",
};

export async function loader({ request, url }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const summaries = await apiClient.application.getSummaries({
    include_life_plan: true,
    include_aspects: true,
    include_chapters: true,
    include_goals: true,
    include_milestones: true,
  });

  return {
    place: initiativePlaceOf(url),
    rootAspect: summaries.root_aspect as AspectSummary | null,
    lifePlan: summaries.life_plan as LifePlan | null,
    allAspects: summaries.aspects as Array<AspectSummary> | null,
    allChapters: summaries.chapters as Array<ChapterSummary> | null,
    allGoals: summaries.goals as Array<GoalSummary> | null,
    allMilestones: summaries.milestones as Array<MilestoneSummary> | null,
  };
}

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, InitiativeCreateFormSchema);

  try {
    const result = await apiClient.initiatives.initiativeCreate(
      initiativeCreateArgs(form),
    );

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(madeInitiativeLocation(url, result.new_initiative.ref_id));
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewInitiative() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";

  return (
    <EntityPanel
      kind="leaf"
      key="initiatives/new"
      fakeKey="initiatives/new"
      returnLocation="/app/workspace/apps/initiatives"
      inputsEnabled={inputsEnabled}
    >
      <InitiativeCreateForm
        {...loaderData}
        topLevelInfo={topLevelInfo}
        inputsEnabled={inputsEnabled}
        actionResult={actionData}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/initiatives",
  ParamsSchema,
  {
    error: () =>
      `There was an error creating the initiative! Please try again!`,
  },
);

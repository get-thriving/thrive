import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { getSuggestedDatesForBigPlanMilestoneDate } from "#/core/common/suggested-date";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";
import { BigPlanMilestoneSourceLink } from "#/core/apps/big_plans/sub/milestones/component/source-link";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
  milestoneId: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string(),
    date: z.string(),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: strataEntityLabel("Milestone"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { milestoneId } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.bigPlans.bigPlanMilestoneLoad({
      ref_id: milestoneId,
      allow_archived: true,
    });

    return {
      milestone: result.big_plan_milestone,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id: bigPlanId, milestoneId } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        await apiClient.bigPlans.bigPlanMilestoneUpdate({
          ref_id: milestoneId,
          name: {
            should_change: true,
            value: form.name,
          },
          date: {
            should_change: true,
            value: form.date,
          },
        });

        return redirect(`/app/workspace/apps/big-plans/${bigPlanId}`);
      }

      case "archive": {
        await apiClient.bigPlans.bigPlanMilestoneArchive({
          ref_id: milestoneId,
        });
        return redirect(`/app/workspace/apps/big-plans/${bigPlanId}`);
      }

      case "remove": {
        await apiClient.bigPlans.bigPlanMilestoneRemove({
          ref_id: milestoneId,
        });
        return redirect(`/app/workspace/apps/big-plans/${bigPlanId}`);
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function BigPlanMilestoneView() {
  const { milestone } = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle" && !milestone.archived;

  return (
    <EntityPanel
      kind="leaflet"
      key={`big-plan-milestone-${milestone.ref_id}`}
      entityType={NamedEntityTag.BIG_PLAN_MILESTONE}
      entityRefId={milestone.ref_id}
      fakeKey={`big-plan-milestone-${milestone.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={milestone.archived}
      returnLocation={`/app/workspace/apps/big-plans/${milestone.big_plan_ref_id}`}
    >
      <GlobalError actionResult={actionData} />
      <StrataSection
        fixed
        id="milestone-properties"
        title="Properties"
        actions={
          <SectionActions
            id="milestone-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Save",
                value: "update",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <Stack direction="row" spacing={1.25}>
          <FormControl sx={{ flexGrow: 3 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={milestone.name}
            />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>
          <BigPlanMilestoneSourceLink bigPlanId={milestone.big_plan_ref_id} />
        </Stack>

        <FormControl fullWidth>
          <InputLabel htmlFor="date-input" id="date" shrink margin="dense">
            Date
          </InputLabel>
          <DateInputWithSuggestions
            name="date"
            label="date"
            inputsEnabled={inputsEnabled}
            defaultValue={milestone.date}
            suggestedDates={getSuggestedDatesForBigPlanMilestoneDate(
              topLevelInfo.today,
            )}
          />
          <FieldError actionResult={actionData} fieldName="/date" />
        </FormControl>
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../../..", ParamsSchema, {
  notFound: (params) => `Could not find milestone #${params.milestoneId}!`,
  error: (params) =>
    `There was an error loading milestone #${params.milestoneId}! Please try again!`,
});

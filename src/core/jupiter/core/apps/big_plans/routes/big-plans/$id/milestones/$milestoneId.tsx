import type { ADate } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";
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
import { noErrorSomeData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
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

// Each row of the inline editor (ADR 0029): a milestone makes no tasks.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("date"), date: z.string() }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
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
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the milestone; the big plan's list of them reloads.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      const result = await apiClient.bigPlans.bigPlanMilestoneUpdate({
        ref_id: milestoneId,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        date:
          row.row === "date"
            ? { should_change: true, value: row.date }
            : { should_change: false },
      });
      return noErrorSomeData({
        updated_milestone: result.updated_big_plan_milestone,
      });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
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
  const rowAction = `/app/workspace/apps/big-plans/${milestone.big_plan_ref_id}/milestones/${milestone.ref_id}`;
  const name = useInlineRow({
    action: rowAction,
    row: "name",
    saved: milestone.name as string,
    toFields: (value: string) => ({ name: value }),
    validate: (value: string) =>
      value.trim() === "" ? "A milestone needs a name" : null,
  });
  const date = useInlineRow({
    action: rowAction,
    row: "date",
    saved: milestone.date as string,
    toFields: (value: string) => ({ date: value }),
    validate: (value: string) =>
      value === "" ? "A milestone needs a day" : null,
  });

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
      <StrataSection fixed id="milestone-properties" title="Properties">
        <Stack direction="row" spacing={1.25}>
          <InlineRowField id="name" label="Name" row={name}>
            <OutlinedInput
              id="name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
              disabled={!inputsEnabled}
              value={name.value}
              onChange={(e) => name.edit(e.target.value)}
              onBlur={() => name.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  name.commit();
                }
              }}
            />
          </InlineRowField>
          <BigPlanMilestoneSourceLink bigPlanId={milestone.big_plan_ref_id} />
        </Stack>

        <InlineRowField id="date" label="Date" row={date}>
          <FormControl fullWidth>
            <DateInputWithSuggestions
              name="date"
              label="Date"
              inputsEnabled={inputsEnabled}
              value={date.value as ADate}
              onChange={(value) => date.commit((value as string) ?? "")}
              suggestedDates={getSuggestedDatesForBigPlanMilestoneDate(
                topLevelInfo.today,
              )}
            />
          </FormControl>
        </InlineRowField>
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../../..", ParamsSchema, {
  notFound: (params) => `Could not find milestone #${params.milestoneId}!`,
  error: (params) =>
    `There was an error loading milestone #${params.milestoneId}! Please try again!`,
});

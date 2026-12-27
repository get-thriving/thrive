import type { HabitStreakInactivePeriod } from "@jupiter/webapi-client";
import { OutlinedInput, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
  useRouteLoaderData,
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import type { loader as habitLoader } from "#/core/apps/habits/routes/habits/habits/$id";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { needsText } from "#/core/infra/component/inline-text-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { noErrorNoData } from "#/core/infra/action-result";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { handleActionApiError } from "#/core/infra/errors.server";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { habitLocation } from "#/core/apps/habits/sub/streak_inactive_period/routes";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
  periodId: z.string(),
});

// Each row of the inline editor (ADR 0029). The WebAPI takes the whole
// period, so a row sends what the page has of the rest with its own fields.
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    row: z.literal("name"),
    name: z.string(),
    startDate: z.string(),
    endDate: z.string(),
  }),
  z.object({
    row: z.literal("dates"),
    name: z.string(),
    startDate: z.string(),
    endDate: z.string(),
  }),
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
  label: strataEntityLabel("Inactive period"),
};

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id: habitId, periodId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again with the habit.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.habits.habitStreakInactivePeriodUpdate({
        ref_id: periodId,
        name: row.name,
        start_date: row.startDate,
        end_date: row.endDate,
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.habits.habitStreakInactivePeriodArchive({
          ref_id: periodId,
        });
        return redirect(habitLocation(habitId, url.search));
      }

      case "remove": {
        await apiClient.habits.habitStreakInactivePeriodRemove({
          ref_id: periodId,
        });
        return redirect(habitLocation(habitId, url.search));
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function StreakInactivePeriodView() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const { id: habitId, periodId } = useParams();
  const [query] = useSearchParams();
  const habit = useRouteLoaderData<typeof habitLoader>(
    "apps/habits/habits/$id",
  );
  const period = habit?.streakInactivePeriods.find(
    (entry) => entry.ref_id === periodId,
  );

  if (habit === undefined || period === undefined) {
    return (
      <EntityPanel
        kind="leaflet"
        key="streak-inactive-period-missing"
        fakeKey="streak-inactive-period-missing"
        inputsEnabled={false}
        returnLocation={habitLocation(habitId!, query.toString())}
      >
        <GlobalError actionResult={actionData} />
        <StrataSection
          id="streak-inactive-period-missing-section"
          fixed
          title="Inactive Period"
        >
          This inactive period is not in the current streak calendar dates.
        </StrataSection>
      </EntityPanel>
    );
  }

  const canWrite =
    !habit.habit.archived &&
    accessStatusAllowsWriterOrAbove(habit.accessStatus);
  const inputsEnabled =
    navigation.state === "idle" && canWrite && !period.archived;

  return (
    <EntityPanel
      kind="leaflet"
      key={`streak-inactive-period-${period.ref_id}`}
      fakeKey={`streak-inactive-period-${period.ref_id}`}
      showArchiveAndRemoveButton
      entityArchived={period.archived}
      entityNotEditable={!canWrite}
      inputsEnabled={inputsEnabled}
      returnLocation={habitLocation(habitId!, query.toString())}
    >
      <GlobalError actionResult={actionData} />
      <StreakInactivePeriodProperties
        action={`/app/workspace/apps/habits/habits/${habitId}/streak-inactive-periods/${period.ref_id}`}
        period={period}
        inputsEnabled={inputsEnabled}
      />
    </EntityPanel>
  );
}

export interface InactivePeriodDatesValue {
  startDate: string;
  endDate: string;
}

/** Why dates would be refused, before they are sent: as the WebAPI checks. */
export function inactivePeriodDatesProblem(
  value: InactivePeriodDatesValue,
): string | null {
  if (value.startDate === "" || value.endDate === "") {
    return "An inactive period needs a start and an end";
  }
  if (value.startDate > value.endDate) {
    return "The start is after the end";
  }
  return null;
}

const nameProblem = needsText("An inactive period needs a name");

/**
 * The period's properties, edited in place (ADR 0029): its name is a row, and
 * its start and end another, as the WebAPI checks them together.
 */
function StreakInactivePeriodProperties(props: {
  action: string;
  period: HabitStreakInactivePeriod;
  inputsEnabled: boolean;
}) {
  const { period } = props;
  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: period.name as string,
    toFields: (value: string) => ({
      name: value,
      startDate: period.start_date,
      endDate: period.end_date,
    }),
    validate: nameProblem,
  });
  const dates = useInlineRow({
    action: props.action,
    row: "dates",
    saved: {
      startDate: period.start_date,
      endDate: period.end_date,
    } as InactivePeriodDatesValue,
    toFields: (value: InactivePeriodDatesValue) => ({
      name: period.name,
      startDate: value.startDate,
      endDate: value.endDate,
    }),
    validate: inactivePeriodDatesProblem,
  });

  return (
    <StrataSection
      fixed
      id="streak-inactive-period-properties"
      title="Inactive Period"
    >
      <InlineRowField id="name" label="Name" row={name}>
        <OutlinedInput
          id="inactive-name"
          name="name"
          inputProps={{ "aria-label": "Name" }}
          fullWidth
          disabled={!props.inputsEnabled}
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

      <InlineRowField id="dates" label="Dates" row={dates}>
        <Stack spacing={1}>
          <OutlinedInput
            id="inactive-start-date"
            name="startDate"
            type="date"
            fullWidth
            inputProps={{ "aria-label": "Start" }}
            readOnly={!props.inputsEnabled}
            disabled={!props.inputsEnabled}
            value={dates.value.startDate}
            onChange={(e) =>
              dates.commit({ ...dates.value, startDate: e.target.value })
            }
          />
          <OutlinedInput
            id="inactive-end-date"
            name="endDate"
            type="date"
            fullWidth
            inputProps={{ "aria-label": "End" }}
            readOnly={!props.inputsEnabled}
            disabled={!props.inputsEnabled}
            value={dates.value.endDate}
            onChange={(e) =>
              dates.commit({ ...dates.value, endDate: e.target.value })
            }
          />
        </Stack>
      </InlineRowField>
    </StrataSection>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("../../..", ParamsSchema, {
  notFound: (params) => `Could not find inactive period #${params.periodId}!`,
  error: (params) =>
    `There was an error loading inactive period #${params.periodId}! Please try again!`,
});

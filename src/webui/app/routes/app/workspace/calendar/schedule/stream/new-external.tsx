import { ScheduleStreamColor } from "@jupiter/webapi-client";
import {
  Divider,
  FormControl,
  InputLabel,
  OutlinedInput,
  Typography,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { ScheduleStreamColorInput } from "@jupiter/core/apps/schedule/component/color-input";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  sourceIcalUrl: z.string(),
  color: z.nativeEnum(ScheduleStreamColor),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New external stream",
};

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const response =
      await apiClient.schedule.scheduleStreamCreateForExternalIcal({
        source_ical_url: form.sourceIcalUrl,
        color: form.color,
      });

    return redirect(
      `/app/workspace/calendar/schedule/stream/${response.new_schedule_stream.ref_id}?${url.searchParams}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function ScheduleStreamNew() {
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const inputsEnabled = navigation.state === "idle";

  return (
    <EntityPanel
      kind="leaf"
      key="schedule-stream/new"
      fakeKey="schedule-stream/new"
      returnLocation={`/app/workspace/calendar/schedule/stream?${query}`}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="schedule-stream-properties"
        title="Properties"
        actions={
          <SectionActions
            id="schedule-stream-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create",
                value: "create",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <Typography variant="body1">
          In Google Calendar be sure to use the secret address in iCal format.
        </Typography>
        <Divider />
        <FormControl fullWidth>
          <InputLabel htmlFor="sourceIcalUrl-input" id="sourceIcalUrl">
            Source iCal URL
          </InputLabel>
          <OutlinedInput
            id="sourceIcalUrl-input"
            label="Source iCal URL"
            name="sourceIcalUrl"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/source_ical_url" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel id="color">Color</InputLabel>
          <ScheduleStreamColorInput
            labelId="color"
            label="Color"
            name="color"
            value={ScheduleStreamColor.BLUE}
            readOnly={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/color" />
        </FormControl>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) =>
    `/app/workspace/calendar/schedule/stream?${searchParams}`,
  ParamsSchema,
  {
    error: () =>
      `There was an error creating the schedule stream! Please try again!`,
  },
);

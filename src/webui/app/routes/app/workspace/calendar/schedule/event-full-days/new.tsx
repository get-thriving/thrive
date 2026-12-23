import type { ScheduleStreamSummary } from "@jupiter/webapi-client";
import {
  Button,
  ButtonGroup,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { useContext, useState } from "react";
import { z } from "zod";
import { aDateSchema } from "@jupiter/core/common/adate-schema";
import { parseForm, parseQuery } from "zodix";
import { calendarLeafReturnLocation } from "@jupiter/core/apps/calendar/component/calendar-navigation";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { ScheduleStreamSelect } from "@jupiter/core/apps/schedule/component/select";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import {
  CREATE_AND_ANOTHER_INTENT,
  createAnotherLocation,
  isCreateAndAnother,
} from "@jupiter/core/infra/create-and-another";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const QuerySchema = z.object({
  date: aDateSchema.optional(),
});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  scheduleStreamRefId: z.string(),
  name: z.string(),
  startDate: z.string(),
  durationDays: z.string().transform((v) => parseInt(v, 10)),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New full days event",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const query = parseQuery(request, QuerySchema);

  const summaryResponse = await apiClient.application.getSummaries({
    include_schedule_streams: true,
  });

  return {
    date: query.date,
    allScheduleStreams:
      summaryResponse.schedule_streams as Array<ScheduleStreamSummary>,
  };
}

export async function action({ request, url }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const response = await apiClient.schedule.scheduleEventFullDaysCreate({
      schedule_stream_ref_id: form.scheduleStreamRefId,
      name: form.name,
      start_date: form.startDate,
      duration_days: form.durationDays,
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/calendar/schedule/event-full-days/${response.new_schedule_event_full_days.ref_id}?${url.searchParams}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function ScheduleEventFullDaysNew() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const inputsEnabled = navigation.state === "idle";

  const [durationDays, setDurationDays] = useState(1);

  return (
    <EntityPanel
      kind="leaf"
      key="schedule-event-full-days/new"
      fakeKey="schedule-event-full-days/new"
      returnLocation={calendarLeafReturnLocation(query)}
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="schedule-event-full-days-properties"
        title="Properties"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="schedule-event-full-days-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create",
                value: "create",
                highlight: true,
              }),
              ActionSingle({
                text: "Create & Another",
                value: CREATE_AND_ANOTHER_INTENT,
              }),
            ]}
          />
        }
      >
        <FormControl fullWidth>
          <InputLabel id="scheduleStreamRefId">Schedule Stream</InputLabel>
          <ScheduleStreamSelect
            labelId="scheduleStreamRefId"
            label="Schedule Stream"
            name="scheduleStreamRefId"
            readOnly={!inputsEnabled}
            allScheduleStreams={loaderData.allScheduleStreams}
            defaultValue={loaderData.allScheduleStreams[0]}
          />
          <FieldError
            actionResult={actionData}
            fieldName="/schedule_stream_ref_id"
          />
        </FormControl>
        <FormControl fullWidth>
          <InputLabel htmlFor="name-input" id="name">
            Name
          </InputLabel>
          <OutlinedInput
            id="name-input"
            label="name"
            name="name"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
          />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel
            htmlFor="startDate-input"
            id="startDate"
            shrink
            margin="dense"
          >
            Start Date
          </InputLabel>
          <OutlinedInput
            id="startDate-input"
            type="date"
            notched
            label="startDate"
            name="startDate"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.date}
          />

          <FieldError actionResult={actionData} fieldName="/start_date" />
        </FormControl>

        <Stack spacing={1.25} direction="row">
          <ButtonGroup variant="outlined" disabled={!inputsEnabled}>
            <Button
              disabled={!inputsEnabled}
              variant={durationDays === 1 ? "contained" : "outlined"}
              onClick={() => setDurationDays(1)}
            >
              1d
            </Button>
            <Button
              disabled={!inputsEnabled}
              variant={durationDays === 3 ? "contained" : "outlined"}
              onClick={() => setDurationDays(3)}
            >
              3d
            </Button>
            <Button
              disabled={!inputsEnabled}
              variant={durationDays === 7 ? "contained" : "outlined"}
              onClick={() => setDurationDays(7)}
            >
              7d
            </Button>
          </ButtonGroup>

          <FormControl fullWidth>
            <InputLabel
              htmlFor="durationDays-input"
              id="durationDays"
              shrink
              margin="dense"
            >
              Duration (Days)
            </InputLabel>
            <OutlinedInput
              id="durationDays-input"
              type="number"
              label="Duration (Days)"
              name="durationDays"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              value={durationDays}
              onChange={(e) => setDurationDays(parseInt(e.target.value, 10))}
            />

            <FieldError actionResult={actionData} fieldName="/duration_days" />
          </FormControl>
        </Stack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/calendar",
  ParamsSchema,
  {
    notFound: () => `Could not find the event full days!`,
    error: () =>
      `There was an error creating the event full days! Please try again!`,
  },
);

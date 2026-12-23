import type { ScheduleStreamSummary } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput } from "@mui/material";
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
import { DateTime } from "luxon";
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { aDateSchema } from "@jupiter/core/common/adate-schema";
import { parseForm, parseQuery } from "zodix";
import {
  parseTimeEventBufferMins,
  timeEventInDayBlockParamsToUtc,
} from "@jupiter/core/common/sub/time_events/time-event";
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
import { TimeEventBuffersEditor } from "@jupiter/core/common/sub/time_events/component/buffers-editor";
import { TimeEventParamsSource } from "@jupiter/core/common/sub/time_events/component/params-source";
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
import { DurationMinsSelect } from "@jupiter/core/common/component/duration-mins-select";

const ParamsSchema = z.object({});

const QuerySchema = z.object({
  date: aDateSchema.optional(),
  initialStartDate: aDateSchema.optional(),
  initialStartTimeInDay: z.string().optional(),
});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  scheduleStreamRefId: z.string(),
  userTimezone: z.string(),
  name: z.string(),
  startDate: z.string(),
  startTimeInDay: z.string().optional(),
  durationMins: z.string().transform((v) => parseInt(v, 10)),
  bufferBeforeMins: z.string().optional(),
  bufferAfterMins: z.string().optional(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New event",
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
    const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
      form,
      form.userTimezone,
    );
    const response = await apiClient.schedule.scheduleEventInDayCreate({
      schedule_stream_ref_id: form.scheduleStreamRefId,
      name: form.name,
      start_date: startDate,
      start_time_in_day: startTimeInDay ?? "",
      duration_mins: form.durationMins,
      buffer_before_mins: parseTimeEventBufferMins(form.bufferBeforeMins),
      buffer_after_mins: parseTimeEventBufferMins(form.bufferAfterMins),
    });

    if (isCreateAndAnother(form.intent)) {
      return redirect(createAnotherLocation(url));
    }

    return redirect(
      `/app/workspace/calendar/schedule/event-in-day/${response.new_schedule_event_in_day.ref_id}?${url.searchParams}`,
    );
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function ScheduleEventInDayNew() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const inputsEnabled = navigation.state === "idle";

  const rightNow = DateTime.local({ zone: topLevelInfo.user.timezone });

  const [startDate, setStartDate] = useState(rightNow.toFormat("yyyy-MM-dd"));
  const [startTimeInDay, setStartTimeInDay] = useState(
    rightNow.toFormat("HH:mm"),
  );
  const [durationMins, setDurationMins] = useState(30);
  const [bufferBeforeMins, setBufferBeforeMins] = useState<number | null>(null);
  const [bufferAfterMins, setBufferAfterMins] = useState<number | null>(null);

  useEffect(() => {
    if (query.get("sourceStartDate") && query.get("sourceStartTimeInDay")) {
      setStartDate(query.get("sourceStartDate")!);
      setStartTimeInDay(query.get("sourceStartTimeInDay")!);
    }
    if (query.get("sourceDurationMins")) {
      setDurationMins(parseInt(query.get("sourceDurationMins")!, 10));
    }
  }, [query]);

  return (
    <EntityPanel
      kind="leaf"
      key="schedule-event-in-day/new"
      fakeKey="schedule-event-in-day/new"
      returnLocation={calendarLeafReturnLocation(query)}
      inputsEnabled={inputsEnabled}
    >
      <TimeEventParamsSource
        startDate={startDate}
        startTimeInDay={startTimeInDay}
        durationMins={durationMins}
      />
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="schedule-event-in-day-properties"
        title="Properties"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="schedule-event-in-day-properties"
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
        <input
          type="hidden"
          name="userTimezone"
          value={topLevelInfo.user.timezone}
        />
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
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />

          <FieldError actionResult={actionData} fieldName="/start_date" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel
            htmlFor="startTimeInDay-input"
            id="startTimeInDay"
            shrink
            margin="dense"
          >
            Start Time
          </InputLabel>
          <OutlinedInput
            id="startTimeInDay-input"
            type="time"
            label="startTimeInDay"
            name="startTimeInDay"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            value={startTimeInDay}
            onChange={(e) => setStartTimeInDay(e.target.value)}
          />

          <FieldError
            actionResult={actionData}
            fieldName="/start_time_in_day"
          />
        </FormControl>

        <DurationMinsSelect
          name="durationMins"
          inputsEnabled={inputsEnabled}
          value={durationMins}
          onChange={(mins) => setDurationMins(mins ?? 0)}
          actionData={actionData}
          fieldName="/duration_mins"
        />

        <TimeEventBuffersEditor
          inputsEnabled={inputsEnabled}
          bufferBeforeMins={bufferBeforeMins}
          bufferAfterMins={bufferAfterMins}
          onBufferBeforeMinsChange={setBufferBeforeMins}
          onBufferAfterMinsChange={setBufferAfterMins}
          actionResult={actionData}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) => calendarLeafReturnLocation(searchParams),
  ParamsSchema,
  {
    error: () =>
      `There was an error creating the event in day! Please try again!`,
  },
);

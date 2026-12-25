import type { ScheduleStreamSummary } from "@jupiter/webapi-client";
import { NamedEntityTag, Contact, Tag } from "@jupiter/webapi-client";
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
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import {
  parseTimeEventBufferMins,
  timeEventInDayBlockParamsToTimezone,
  timeEventInDayBlockParamsToUtc,
} from "@jupiter/core/common/sub/time_events/time-event";
import { isCorePropertyEditable } from "@jupiter/core/apps/schedule/sub/event_in_day/root";
import { EntityNoteEditor } from "@jupiter/core/infra/component/entity-note-editor";
import { calendarLeafReturnLocation } from "@jupiter/core/apps/calendar/component/calendar-navigation";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { ScheduleEventInDayEditor } from "@jupiter/core/apps/schedule/sub/event_in_day/component/editor";
import { TimeEventParamsSource } from "@jupiter/core/common/sub/time_events/component/params-source";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { basicShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    userTimezone: z.string(),
    name: z.string(),
    startDate: z.string(),
    startTimeInDay: z.string().optional(),
    durationMins: z.string().transform((v) => parseInt(v, 10)),
    bufferBeforeMins: z.string().optional(),
    bufferAfterMins: z.string().optional(),
  }),
  z.object({
    intent: z.literal("change-schedule-stream"),
    scheduleStreamRefId: z.string(),
  }),
  z.object({
    intent: z.literal("create-note"),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
  z.object({
    intent: z.literal("create-publish"),
    publishOwner: z.string(),
  }),
  z.object({
    intent: z.literal("activate-publish"),
    publishEntityRefId: z.string(),
  }),
  z.object({
    intent: z.literal("to-draft-publish"),
    publishEntityRefId: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Event"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [summaryResponse, response, allTags, allContacts] = await Promise.all(
      [
        apiClient.application.getSummaries({
          include_schedule_streams: true,
        }),
        apiClient.schedule.scheduleEventInDayLoad({
          ref_id: id,
          allow_archived: true,
        }),
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        apiClient.contacts.contactFind({
          allow_archived: false,
        }),
      ],
    );

    const summaryStreams =
      (summaryResponse.schedule_streams as Array<ScheduleStreamSummary>) ?? [];
    const allScheduleStreams = summaryStreams.some(
      (stream) => stream.ref_id === response.schedule_stream.ref_id,
    )
      ? summaryStreams
      : [...summaryStreams, response.schedule_stream];

    return {
      allScheduleStreams,
      scheduleEventInDay: response.schedule_event_in_day,
      timeEventInDayBlock: response.time_event_in_day_block,
      note: response.note,
      tags: response.tags as Array<Tag>,
      contacts:
        (
          response as {
            contacts?: Array<Contact>;
          }
        ).contacts ?? [],
      location: response.location ?? null,
      allTags: allTags.tags as Array<Tag>,
      allContacts: allContacts.contacts as Array<Contact>,
      publishEntity: response.publish_entity ?? null,
      owner: response.owner,
      accessStatus: response.access_status ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, url, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        const { startDate, startTimeInDay } = timeEventInDayBlockParamsToUtc(
          form,
          form.userTimezone,
        );
        await apiClient.schedule.scheduleEventInDayUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          start_date: {
            should_change: true,
            value: startDate,
          },
          start_time_in_day: {
            should_change: true,
            value: startTimeInDay ?? "",
          },
          duration_mins: {
            should_change: true,
            value: form.durationMins,
          },
          buffer_before_mins: {
            should_change: true,
            value: parseTimeEventBufferMins(form.bufferBeforeMins),
          },
          buffer_after_mins: {
            should_change: true,
            value: parseTimeEventBufferMins(form.bufferAfterMins),
          },
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "change-schedule-stream": {
        await apiClient.schedule.scheduleEventInDayChangeScheduleStream({
          ref_id: id,
          schedule_stream_ref_id: form.scheduleStreamRefId,
        });
        return redirect(
          `/app/workspace/calendar/schedule/event-in-day/${id}?${url.searchParams}`,
        );
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.SCHEDULE_EVENT_IN_DAY, id),
          content: [],
        });
        return redirect(
          `/app/workspace/calendar/schedule/event-in-day/${id}?${url.searchParams}`,
        );
      }

      case "archive": {
        await apiClient.schedule.scheduleEventInDayArchive({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "remove": {
        await apiClient.schedule.scheduleEventInDayRemove({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-in-day/${id}?${url.searchParams}`,
        );
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-in-day/${id}?${url.searchParams}`,
        );
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-in-day/${id}?${url.searchParams}`,
        );
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function ScheduleEventInDayViewOne() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();
  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.scheduleEventInDay.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const corePropertyEditable = isCorePropertyEditable(
    loaderData.scheduleEventInDay,
  );

  const blockParamsInTz = timeEventInDayBlockParamsToTimezone(
    {
      startDate: loaderData.timeEventInDayBlock.start_date,
      startTimeInDay: loaderData.timeEventInDayBlock.start_time_in_day,
    },
    topLevelInfo.user.timezone,
  );
  const [startDate, setStartDate] = useState(blockParamsInTz.startDate);
  const [startTimeInDay, setStartTimeInDay] = useState(
    blockParamsInTz.startTimeInDay!,
  );
  const [durationMins, setDurationMins] = useState(
    loaderData.timeEventInDayBlock.duration_mins,
  );
  const [bufferBeforeMins, setBufferBeforeMins] = useState<number | null>(
    loaderData.timeEventInDayBlock.buffer_before_mins ?? null,
  );
  const [bufferAfterMins, setBufferAfterMins] = useState<number | null>(
    loaderData.timeEventInDayBlock.buffer_after_mins ?? null,
  );

  useEffect(() => {
    const blockParamsInTz = timeEventInDayBlockParamsToTimezone(
      {
        startDate: loaderData.timeEventInDayBlock.start_date,
        startTimeInDay: loaderData.timeEventInDayBlock.start_time_in_day,
      },
      topLevelInfo.user.timezone,
    );
    setStartDate(blockParamsInTz.startDate);
    setStartTimeInDay(blockParamsInTz.startTimeInDay!);
    setDurationMins(loaderData.timeEventInDayBlock.duration_mins);
    setBufferBeforeMins(
      loaderData.timeEventInDayBlock.buffer_before_mins ?? null,
    );
    setBufferAfterMins(
      loaderData.timeEventInDayBlock.buffer_after_mins ?? null,
    );
  }, [loaderData.timeEventInDayBlock, topLevelInfo.user.timezone]);

  // The slot the calendar was opened on wins over the block's own times,
  // once the block's have been put in place.
  const [debounceForeign, setDebounceForeign] = useState(false);
  useEffect(() => {
    const timer = setTimeout(() => setDebounceForeign(true), 100);
    return () => clearTimeout(timer);
  }, []);
  useEffect(() => {
    if (!debounceForeign) {
      return;
    }
    if (query.get("sourceStartDate") && query.get("sourceStartTimeInDay")) {
      setStartDate(query.get("sourceStartDate")!);
      setStartTimeInDay(query.get("sourceStartTimeInDay")!);
    }
    if (query.get("sourceDurationMins")) {
      setDurationMins(parseInt(query.get("sourceDurationMins")!, 10));
    }
  }, [query, debounceForeign]);

  return (
    <EntityPanel
      kind="leaf"
      key={`schedule-event-in-day-${loaderData.scheduleEventInDay.ref_id}`}
      entityType={NamedEntityTag.SCHEDULE_EVENT_IN_DAY}
      entityRefId={loaderData.scheduleEventInDay.ref_id}
      fakeKey={`schedule-event-in-day-${loaderData.scheduleEventInDay.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityNotEditable={!corePropertyEditable}
      entityArchived={loaderData.scheduleEventInDay.archived}
      returnLocation={calendarLeafReturnLocation(query)}
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <TimeEventParamsSource
        startDate={startDate}
        startTimeInDay={startTimeInDay}
        durationMins={durationMins}
      />
      <GlobalError actionResult={actionData} />
      <ScheduleEventInDayEditor
        scheduleEventInDay={loaderData.scheduleEventInDay}
        timeEventInDayBlock={loaderData.timeEventInDayBlock}
        allScheduleStreams={loaderData.allScheduleStreams}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        location={loaderData.location}
        allTags={loaderData.allTags}
        allContacts={loaderData.allContacts}
        inputsEnabled={inputsEnabled}
        corePropertyEditable={corePropertyEditable}
        topLevelInfo={topLevelInfo}
        actionResult={actionData}
        entityOwnerRefId={loaderData.owner?.ref_id}
        startDate={startDate}
        startTimeInDay={startTimeInDay}
        durationMins={durationMins}
        bufferBeforeMins={bufferBeforeMins}
        bufferAfterMins={bufferAfterMins}
        onStartDateChange={setStartDate}
        onStartTimeInDayChange={setStartTimeInDay}
        onDurationMinsChange={setDurationMins}
        onBufferBeforeMinsChange={setBufferBeforeMins}
        onBufferAfterMinsChange={setBufferAfterMins}
      />

      <SectionCard
        title="Note"
        actions={
          <SectionActions
            id="inbox-task-note"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create Note",
                value: "create-note",
                highlight: false,
                disabled: loaderData.note !== null,
              }),
            ]}
          />
        }
      >
        {loaderData.note && (
          <>
            <EntityNoteEditor
              initialNote={loaderData.note}
              inputsEnabled={inputsEnabled}
            />
          </>
        )}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (_params, searchParams) => calendarLeafReturnLocation(searchParams),
  ParamsSchema,
  {
    notFound: (params) => `Could not find event in day #${params.id}!`,
    error: (params) =>
      `There was an error loading event in day #${params.id}! Please try again!`,
  },
);

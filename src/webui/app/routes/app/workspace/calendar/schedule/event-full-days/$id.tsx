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
import { isCorePropertyEditable } from "@jupiter/core/apps/schedule/sub/event_full_days/root";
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
import { ScheduleEventFullDaysEditor } from "@jupiter/core/apps/schedule/sub/event_full_days/component/editor";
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
    name: z.string(),
    startDate: z.string(),
    durationDays: z.string().transform((v) => parseInt(v, 10)),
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
        apiClient.schedule.scheduleEventFullDaysLoad({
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
      scheduleEventFullDays: response.schedule_event_full_days,
      timeEventFullDaysBlock: response.time_event_full_days_block,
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
        await apiClient.schedule.scheduleEventFullDaysUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          start_date: {
            should_change: true,
            value: form.startDate,
          },
          duration_days: {
            should_change: true,
            value: form.durationDays,
          },
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "change-schedule-stream": {
        await apiClient.schedule.scheduleEventFullDaysChangeScheduleStream({
          ref_id: id,
          schedule_stream_ref_id: form.scheduleStreamRefId,
        });
        return redirect(
          `/app/workspace/calendar/schedule/event-full-days/${id}?${url.searchParams}`,
        );
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS, id),
          content: [],
        });
        return redirect(
          `/app/workspace/calendar/schedule/event-full-days/${id}?${url.searchParams}`,
        );
      }

      case "archive": {
        await apiClient.schedule.scheduleEventFullDaysArchive({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "remove": {
        await apiClient.schedule.scheduleEventFullDaysRemove({
          ref_id: id,
        });
        return redirect(calendarLeafReturnLocation(url.searchParams));
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-full-days/${id}?${url.searchParams}`,
        );
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-full-days/${id}?${url.searchParams}`,
        );
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(
          `/app/workspace/calendar/schedule/event-full-days/${id}?${url.searchParams}`,
        );
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function ScheduleEventFullDaysViewOne() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();
  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.scheduleEventFullDays.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const corePropertyEditable = isCorePropertyEditable(
    loaderData.scheduleEventFullDays,
  );

  const [durationDays, setDurationDays] = useState(
    loaderData.timeEventFullDaysBlock.duration_days,
  );
  useEffect(() => {
    setDurationDays(loaderData.timeEventFullDaysBlock.duration_days);
  }, [loaderData.timeEventFullDaysBlock.duration_days]);

  return (
    <EntityPanel
      kind="leaf"
      key={`schedule-event-full-days-${loaderData.scheduleEventFullDays.ref_id}`}
      entityType={NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS}
      entityRefId={loaderData.scheduleEventFullDays.ref_id}
      fakeKey={`schedule-event-full-days-${loaderData.scheduleEventFullDays.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityNotEditable={!corePropertyEditable}
      entityArchived={loaderData.scheduleEventFullDays.archived}
      returnLocation={calendarLeafReturnLocation(query)}
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <ScheduleEventFullDaysEditor
        scheduleEventFullDays={loaderData.scheduleEventFullDays}
        timeEventFullDaysBlock={loaderData.timeEventFullDaysBlock}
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
        durationDays={durationDays}
        onDurationDaysChange={setDurationDays}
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
  "/app/workspace/calendar",
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find event full days with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading event full days with ID ${params.id}! Please try again!`,
  },
);

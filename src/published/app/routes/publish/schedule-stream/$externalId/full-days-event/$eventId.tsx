import { NamedEntityTag } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs, MetaFunction } from "react-router";
import { useSearchParams } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedScheduleEventFullDaysView } from "~/rendering/published-schedule-event-full-days";

const ParamsSchema = z.object({
  externalId: z.string(),
  eventId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId, eventId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result =
      await apiClient.schedule.scheduleEventFullDaysLoadPublicFromScheduleStream(
        {
          external_id: externalId,
          ref_id: eventId,
        },
      );

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
        name: result.schedule_event_full_days.name,
        note: result.note,
        dateModified: result.schedule_event_full_days.last_modified_time,
      }),
      externalId,
      scheduleEventFullDays: result.schedule_event_full_days,
      timeEventFullDaysBlock: result.time_event_full_days_block,
      scheduleStream: result.schedule_stream,
      note: result.note ?? null,
      tags: result.tags ?? [],
      contacts: result.contacts ?? [],
      location: result.location ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

export default function PublishedScheduleStreamFullDaysEvent() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const [query] = useSearchParams();

  return (
    <EntityPanel
      kind="leaflet"
      key={`published-schedule-event-full-days-${loaderData.scheduleEventFullDays.ref_id}`}
      fakeKey={`published-schedule-event-full-days-${loaderData.scheduleEventFullDays.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      returnLocation={`/schedule-stream/${loaderData.externalId}?${query}`}
    >
      <PublishedScheduleEventFullDaysView
        scheduleEventFullDays={loaderData.scheduleEventFullDays}
        timeEventFullDaysBlock={loaderData.timeEventFullDaysBlock}
        scheduleStream={loaderData.scheduleStream}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        location={loaderData.location}
        note={loaderData.note}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/schedule-stream/${params.externalId}`,
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find full-days event ${params.eventId} in published stream ${params.externalId}!`,
    error: (params) =>
      `There was an error loading full-days event ${params.eventId}! Please try again!`,
  },
);

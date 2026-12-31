import { NamedEntityTag } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs, MetaFunction } from "react-router";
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
import { PublishedScheduleEventInDayView } from "~/rendering/published-schedule-event-in-day";

const ParamsSchema = z.object({
  externalId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result = await apiClient.schedule.scheduleEventInDayLoadPublic({
      external_id: externalId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
        name: result.schedule_event_in_day.name,
        note: result.note,
        dateModified: result.schedule_event_in_day.last_modified_time,
      }),
      scheduleEventInDay: result.schedule_event_in_day,
      timeEventInDayBlock: result.time_event_in_day_block,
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

export default function PublishedScheduleEventInDay() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`published-schedule-event-in-day-${loaderData.scheduleEventInDay.ref_id}`}
      fakeKey={`published-schedule-event-in-day-${loaderData.scheduleEventInDay.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
    >
      <PublishedScheduleEventInDayView
        scheduleEventInDay={loaderData.scheduleEventInDay}
        timeEventInDayBlock={loaderData.timeEventInDayBlock}
        scheduleStream={loaderData.scheduleStream}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        location={loaderData.location}
        note={loaderData.note}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) =>
    `Could not find published schedule event ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published schedule event ${params.externalId}! Please try again!`,
});

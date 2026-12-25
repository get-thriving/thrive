import { NamedEntityTag } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  MetaFunction,
  ShouldRevalidateFunction,
} from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { metricEntryName } from "@jupiter/core/apps/metrics/sub/entry/root";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { ignoringSectionFilterChanges } from "@jupiter/core/infra/section-filters";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedMetricEntryView } from "~/rendering/published-metric-entry";

const ParamsSchema = z.object({
  externalId: z.string(),
  entryId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId, entryId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result = await apiClient.metrics.metricEntryLoadPublicFromMetric({
      external_id: externalId,
      ref_id: entryId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.METRIC_ENTRY,
        name: metricEntryName(result.metric_entry),
        note: result.note,
        dateModified: result.metric_entry.last_modified_time,
      }),
      externalId,
      metricEntry: result.metric_entry,
      tags: result.tags ?? [],
      contacts: result.contacts ?? [],
      note: result.note ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

// The filters of the page this opens over are no reason to load it again.
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({ defaultShouldRevalidate }) => defaultShouldRevalidate,
  );

export default function PublishedMetricEntryFromMetric() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaflet"
      key={`published-metric-entry-${loaderData.metricEntry.ref_id}`}
      fakeKey={`published-metric-entry-${loaderData.metricEntry.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      returnLocation={`/metric/${loaderData.externalId}`}
    >
      <PublishedMetricEntryView
        metricEntry={loaderData.metricEntry}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        note={loaderData.note}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/metric/${params.externalId}`,
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find metric entry ${params.entryId} in published metric ${params.externalId}!`,
    error: (params) =>
      `There was an error loading metric entry ${params.entryId}! Please try again!`,
  },
);

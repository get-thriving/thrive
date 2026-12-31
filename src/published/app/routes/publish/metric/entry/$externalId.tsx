import { NamedEntityTag } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs, MetaFunction } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { metricEntryName } from "@jupiter/core/apps/metrics/sub/entry/root";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedMetricEntryView } from "~/rendering/published-metric-entry";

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

    const result = await apiClient.metrics.metricEntryLoadPublic({
      external_id: externalId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.METRIC_ENTRY,
        name: metricEntryName(result.metric_entry),
        note: result.note,
        dateModified: result.metric_entry.last_modified_time,
      }),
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

export default function PublishedMetricEntry() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`published-metric-entry-${loaderData.metricEntry.ref_id}`}
      fakeKey={`published-metric-entry-${loaderData.metricEntry.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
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

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) =>
    `Could not find published metric entry ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published metric entry ${params.externalId}! Please try again!`,
});

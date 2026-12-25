import type { Contact, Tag } from "@jupiter/webapi-client";
import { DocsHelpSubject, NamedEntityTag } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  MetaFunction,
  ShouldRevalidateFunction,
} from "react-router";
import { Outlet } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { MetricGraph } from "@jupiter/core/apps/metrics/component/metric-graph";
import { MetricEntryStack } from "@jupiter/core/apps/metrics/sub/entry/component/stack";
import type { MetricEntryLinks } from "@jupiter/core/apps/metrics/sub/entry/history";
import {
  metricEntriesWith,
  metricEntryChanges,
  newestFirst,
} from "@jupiter/core/apps/metrics/sub/entry/history";
import { parseParams } from "zodix";
import { EntityNoNothingCard } from "@jupiter/core/infra/component/entity-no-nothing-card";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  FilterManyOptions,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { useSectionFilters } from "@jupiter/core/infra/component/use-section-filter";
import { ignoringSectionFilterChanges } from "@jupiter/core/infra/section-filters";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";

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

    const response = await apiClient.metrics.metricLoadPublic({
      external_id: externalId,
      include_entry_tags_and_contacts: true,
    });

    const metricEntryContactsByRefId: { [key: string]: Array<Contact> } =
      response.metric_entry_contacts ?? {};

    const tagsByMetricEntryRefId: { [key: string]: Array<Tag> } = {};
    for (const entryTags of response.metric_entry_tags) {
      tagsByMetricEntryRefId[entryTags.metric_entry_ref_id] = entryTags.tags;
    }

    const allEntryTags = Object.values(tagsByMetricEntryRefId)
      .flat()
      .filter(
        (tag, index, tags) =>
          tags.findIndex((other) => other.ref_id === tag.ref_id) === index,
      );
    const allContacts = Object.values(metricEntryContactsByRefId)
      .flat()
      .filter(
        (contact, index, contacts) =>
          contacts.findIndex((other) => other.ref_id === contact.ref_id) ===
          index,
      );

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.METRIC,
        name: response.metric.name,
        summary: `${response.metric_entries.length} entries`,
        dateModified: response.metric.last_modified_time,
        ogType: "website",
      }),
      externalId,
      metric: response.metric,
      metricEntries: response.metric_entries,
      tagsByMetricEntryRefId,
      metricEntryContactsByRefId,
      allEntryTags,
      allContacts,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

// Single fetch only skips a loader on navigation when the route says it may be
// skipped, so keep the default (don't refetch this parent when only a child
// param changed).
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({ defaultShouldRevalidate }) => defaultShouldRevalidate,
  );

const PANEL_ID = "published-metric";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  contacts: z.array(z.string()).default([]),
});

export default function PublishedMetric() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const [
    { tags: selectedTagsRefId, contacts: selectedContactsRefId },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);

  const links: MetricEntryLinks = {
    tagsOf: (entry) => loaderData.tagsByMetricEntryRefId[entry.ref_id] ?? [],
    contactsOf: (entry) =>
      loaderData.metricEntryContactsByRefId[entry.ref_id] ?? [],
  };
  const allEntriesSorted = newestFirst(loaderData.metricEntries);
  const changes = metricEntryChanges(
    allEntriesSorted,
    loaderData.metric.metric_direction,
  );
  const filteredEntries = metricEntriesWith(allEntriesSorted, links, {
    tags: selectedTagsRefId,
    contacts: selectedContactsRefId,
  });

  return (
    <EntityPanel
      kind="leaf"
      key={`published-metric-${loaderData.metric.ref_id}`}
      fakeKey={`published-metric-${loaderData.metric.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
    >
      <NestingAwareBlock>
        <SectionCard
          title={loaderData.metric.name}
          actions={
            <SectionActions
              id="published-metric-entries"
              topLevelInfo={topLevelInfo}
              inputsEnabled={false}
              actions={[
                FilterManyOptions(
                  "Tags",
                  loaderData.allEntryTags.map((tag) => ({
                    value: tag.ref_id,
                    text: tag.name,
                  })),
                  selectedTagsRefId,
                  (tags) => setFilters({ tags }),
                ),
                FilterManyOptions(
                  "Contacts",
                  loaderData.allContacts.map((contact) => ({
                    value: contact.ref_id,
                    text: contact.name,
                  })),
                  selectedContactsRefId,
                  (contacts) => setFilters({ contacts }),
                ),
              ]}
            />
          }
        >
          <MetricGraph sortedMetricEntries={filteredEntries} />

          {filteredEntries.length === 0 && (
            <EntityNoNothingCard
              title="Nothing To Show"
              message="There are no metric entries to show with the current filters."
              helpSubject={DocsHelpSubject.METRICS}
            />
          )}

          <MetricEntryStack
            entries={filteredEntries}
            changes={changes}
            linkOf={(entry) =>
              `/metric/${loaderData.externalId}/${entry.ref_id}`
            }
            {...links}
          />
        </SectionCard>
      </NestingAwareBlock>

      <Outlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) => `Could not find published metric ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published metric ${params.externalId}! Please try again!`,
});

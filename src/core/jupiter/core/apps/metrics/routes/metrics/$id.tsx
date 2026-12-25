import type { Contact, Tag } from "@jupiter/webapi-client";
import { DocsHelpSubject, NamedEntityTag } from "@jupiter/webapi-client";
import TuneIcon from "@mui/icons-material/Tune";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { MetricGraph } from "#/core/apps/metrics/component/metric-graph";
import { MetricEntryStack } from "#/core/apps/metrics/sub/entry/component/stack";
import type { MetricEntryLinks } from "#/core/apps/metrics/sub/entry/history";
import {
  metricEntriesWith,
  metricEntryChanges,
  newestFirst,
} from "#/core/apps/metrics/sub/entry/history";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { makeBranchErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  NavSingle,
  FilterManyOptions,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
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
  displayType: DisplayType.BRANCH,
  strata: { size: "M", grow: true } satisfies StrataHandle,
  label: strataEntityLabel("Metric"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [response, allTags, allContacts] = await Promise.all([
      apiClient.metrics.metricLoad({
        ref_id: id,
        allow_archived: true,
        allow_archived_entries: false,
        include_entry_tags_and_contacts: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
    ]);

    const metricEntryContactsByRefId: { [key: string]: Array<Contact> } =
      response.metric_entry_contacts ?? {};

    return {
      metric: response.metric,
      metricEntries: response.metric_entries,
      metricEntryTags: response.metric_entry_tags,
      allTags: allTags.tags,
      allContacts: allContacts.contacts as Array<Contact>,
      metricEntryContactsByRefId,
      publishEntity: response.publish_entity ?? null,
      owner: response.owner,
      accessStatus: response.access_status ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.metrics.metricArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/metrics`);
      }

      case "remove": {
        await apiClient.metrics.metricRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/metrics`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/metrics/${id}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}
export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "metric";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  contacts: z.array(z.string()).default([]),
});

export default function Metric() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.metric.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const [
    { tags: selectedTagsRefId, contacts: selectedContactsRefId },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);

  const tagsByMetricEntryRefId = new Map<string, Tag[]>(
    loaderData.metricEntryTags.map((et) => [et.metric_entry_ref_id, et.tags]),
  );
  const links: MetricEntryLinks = {
    tagsOf: (entry) => tagsByMetricEntryRefId.get(entry.ref_id) ?? [],
    contactsOf: (entry) =>
      loaderData.metricEntryContactsByRefId[entry.ref_id] ?? [],
  };

  const allEntriesSorted = newestFirst(loaderData.metricEntries);
  const changes = metricEntryChanges(
    allEntriesSorted,
    loaderData.metric.metric_direction,
  );
  const sortedEntries = metricEntriesWith(allEntriesSorted, links, {
    tags: selectedTagsRefId,
    contacts: selectedContactsRefId,
  });

  return (
    <EntityPanel
      kind="branch"
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.metric.archived}
      key={`metric-${loaderData.metric.ref_id}`}
      entityType={NamedEntityTag.METRIC}
      entityRefId={loaderData.metric.ref_id}
      returnLocation="/app/workspace/apps/metrics"
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
      actions={
        <SectionActions
          id={`metric-${loaderData.metric.ref_id}-actions`}
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          actions={[
            NavSingle({
              id: "branch-new-leaf-entity",
              text: "New",
              link: `/app/workspace/apps/metrics/${loaderData.metric.ref_id}/entries/new`,
              disabled: loaderData.metric.archived,
            }),
            NavSingle({
              text: "Details",
              icon: <TuneIcon />,
              link: `/app/workspace/apps/metrics/${loaderData.metric.ref_id}/details`,
            }),
            FilterManyOptions(
              "Tags",
              loaderData.allTags.map((tag) => ({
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
      <NestingAwareBlock>
        <MetricGraph sortedMetricEntries={sortedEntries} />

        {sortedEntries.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no metric entries to show. You can create a new metric entry."
            newEntityLocations={`/app/workspace/apps/metrics/${loaderData.metric.ref_id}/entries/new`}
            helpSubject={DocsHelpSubject.METRICS}
          />
        )}

        <MetricEntryStack
          entries={sortedEntries}
          changes={changes}
          linkOf={(entry) =>
            `/app/workspace/apps/metrics/${loaderData.metric.ref_id}/entries/${entry.ref_id}`
          }
          {...links}
        />
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/metrics",
  ParamsSchema,
  {
    notFound: (params) => `Could not find metric #${params.id}!`,
    error: (params) =>
      `There was an error loading metric #${params.id}! Please try again!`,
  },
);

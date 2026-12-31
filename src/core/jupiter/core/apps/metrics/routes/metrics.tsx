import { z } from "zod";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useContext } from "react";
import { DocsHelpSubject } from "@jupiter/webapi-client";
import type { MetricFindResponseEntry, Tag } from "@jupiter/webapi-client";

import EntityIconComponent from "#/core/infra/component/entity-icon";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { SyncChip } from "#/core/common/component/sync-chip";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { useOpenDefaultBranch } from "#/core/infra/component/layout/use-open-default-branch";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { IsKeyTag } from "#/core/common/component/is-key-tag";
import {
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { passesFilter } from "#/core/infra/section-filters";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "S", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const metricResponse = await apiClient.metrics.metricFind({
    allow_archived: false,
    include_notes: false,
    include_entries: false,
    include_collection_inbox_tasks: false,
    include_metric_entry_notes: false,
    include_tags: true,
  });

  const allTags = await apiClient.tags.tagFind({
    allow_archived: false,
  });

  await openDefaultBranch(request, apiClient, TRUNK_PATH, (_today, userRefId) =>
    firstMetricPath(metricResponse.entries, userRefId),
  );

  return {
    entries: metricResponse.entries,
    allTags: allTags.tags as Array<Tag>,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "metrics";
const TRUNK_PATH = "/app/workspace/apps/metrics";

/** Where the first metric of the list is, the user's own first. */
function firstMetricPath(
  entries: Array<MetricFindResponseEntry>,
  userRefId: string,
): string | undefined {
  const first =
    entries.find((entry) => entry.owner.ref_id === userRefId) ?? entries[0];
  return first === undefined
    ? undefined
    : `${TRUNK_PATH}/${first.metric.ref_id}`;
}

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
});

export default function Metrics() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const [{ tags: selectedTagsRefId }, setFilters] = useSectionFilters(
    PANEL_ID,
    FILTERS,
  );

  const entriesFilteredByTag = loaderData.entries.filter(
    (entry: MetricFindResponseEntry) => {
      return passesFilter(selectedTagsRefId, entry.tags);
    },
  );

  useOpenDefaultBranch(
    firstMetricPath(loaderData.entries, topLevelInfo.user.ref_id),
  );

  return (
    <EntityPanel
      kind="trunk"
      key={"metrics"}
      count={entriesFilteredByTag.length}
      actions={
        <SectionActions
          id="metrics"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/metrics/new",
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
          ]}
        />
      }
      returnLocation="/app/workspace"
    >
      <NestingAwareBlock>
        {loaderData.entries.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no metrics to show. You can create a new metric."
            newEntityLocations="/app/workspace/apps/metrics/new"
            helpSubject={DocsHelpSubject.METRICS}
          />
        )}
        <EntityStack>
          {entriesFilteredByTag.map((entry: MetricFindResponseEntry) => (
            <EntityCard
              entityId={`metric-${entry.metric.ref_id}`}
              key={entry.metric.ref_id}
            >
              <UserLightChip
                user={entry.owner}
                currentUserRefId={topLevelInfo.user.ref_id}
              />
              <EntityLink
                to={`/app/workspace/apps/metrics/${entry.metric.ref_id}`}
              >
                {entry.metric.icon && (
                  <EntityIconComponent icon={entry.metric.icon} />
                )}
                <IsKeyTag isKey={entry.metric.is_key} />
                <EntityNameComponent name={entry.metric.name} />
                <SyncChip kind="metric" entity={entry.metric} />
                {entry?.tags?.map((tag: Tag) => (
                  <TagTag key={tag.ref_id} tag={tag} />
                ))}
              </EntityLink>
            </EntityCard>
          ))}
        </EntityStack>
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the metrics! Please try again!`,
});

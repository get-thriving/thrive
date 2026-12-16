import { z } from "zod";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import type { SmartListFindResponseEntry, Tag } from "@jupiter/webapi-client";
import { DocsHelpSubject } from "@jupiter/webapi-client";
import { useContext } from "react";

import EntityIconComponent from "#/core/infra/component/entity-icon";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { useOpenDefaultBranch } from "#/core/infra/component/layout/use-open-default-branch";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "S", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const smartListResponse = await apiClient.smartLists.smartListFind({
    allow_archived: false,
    include_notes: false,
    include_tags: true,
    include_items: false,
    include_item_notes: false,
  });

  const allTags = await apiClient.tags.tagFind({
    allow_archived: false,
  });

  await openDefaultBranch(request, apiClient, TRUNK_PATH, (_today, userRefId) =>
    firstSmartListPath(smartListResponse.entries, userRefId),
  );

  return {
    entries: smartListResponse.entries,
    allTags: allTags.tags as Array<Tag>,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "smart-lists";
const TRUNK_PATH = "/app/workspace/apps/smart-lists";

/** Where the first smart list of the list is, the user's own first. */
function firstSmartListPath(
  entries: Array<SmartListFindResponseEntry>,
  userRefId: string,
): string | undefined {
  const first =
    entries.find((entry) => entry.owner.ref_id === userRefId) ?? entries[0];
  return first === undefined
    ? undefined
    : `${TRUNK_PATH}/${first.smart_list.ref_id}`;
}

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
});

export default function SmartLists() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const smartListTagsBySmartListRefId = new Map<string, Array<Tag>>();
  for (const entry of loaderData.entries) {
    smartListTagsBySmartListRefId.set(
      entry.smart_list.ref_id,
      entry.tags ?? [],
    );
  }

  const [{ tags: selectedTagsRefId }, setFilters] = useSectionFilters(
    PANEL_ID,
    FILTERS,
  );
  const filteredEntries = loaderData.entries.filter((entry) => {
    if (selectedTagsRefId.length === 0) {
      return true;
    }
    const tags =
      smartListTagsBySmartListRefId.get(entry.smart_list.ref_id) ?? [];
    return tags.some((tag) => selectedTagsRefId.includes(tag.ref_id));
  });

  useOpenDefaultBranch(
    firstSmartListPath(loaderData.entries, topLevelInfo.user.ref_id),
  );

  return (
    <EntityPanel
      kind="trunk"
      key={"smart-lists"}
      count={filteredEntries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="smart-lists"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/smart-lists/new",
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
    >
      <NestingAwareBlock>
        <EntityStack>
          {filteredEntries.length === 0 && (
            <EntityNoNothingCard
              title="You Have To Start Somewhere"
              message="There are no smart lists to show. You can create a new smart list."
              newEntityLocations="/app/workspace/apps/smart-lists/new"
              helpSubject={DocsHelpSubject.SMART_LISTS}
            />
          )}
          {filteredEntries.map((entry) => (
            <EntityCard
              key={`smart-list-${entry.smart_list.ref_id}`}
              entityId={`smart-list-${entry.smart_list.ref_id}`}
            >
              <UserLightChip
                user={entry.owner}
                currentUserRefId={topLevelInfo.user.ref_id}
              />
              <EntityLink
                to={`/app/workspace/apps/smart-lists/${entry.smart_list.ref_id}`}
              >
                {entry.smart_list.icon && (
                  <EntityIconComponent icon={entry.smart_list.icon} />
                )}
                <EntityNameComponent name={entry.smart_list.name} />
                {entry.tags.map((tag) => (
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
  error: () => `There was an error loading the smart lists! Please try again!`,
});

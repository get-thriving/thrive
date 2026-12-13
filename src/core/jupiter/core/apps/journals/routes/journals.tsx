import { z } from "zod";
import type {
  ADate,
  JournalFindResultEntry,
  Tag,
} from "@jupiter/webapi-client";
import { DocsHelpSubject } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useContext } from "react";
import TuneIcon from "@mui/icons-material/Tune";
import QuestionAnswerIcon from "@mui/icons-material/QuestionAnswer";

import {
  BY_YEAR_AND_MONTH,
  buildPeriodTree,
  periodHolds,
  pickLatest,
} from "#/core/common/period-tree";
import { PeriodTreeView } from "#/core/common/component/period-tree-view";
import { useOpenLatestBranch } from "#/core/infra/component/layout/use-open-latest-branch";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  FilterManyOptions,
  SectionActions,
  NavSingle,
} from "#/core/infra/component/section-actions";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { openLatestBranch } from "#/core/infra/open-latest-branch.server";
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
  const [response, journalSettingsResponse, allTags] = await Promise.all([
    apiClient.journals.journalFind({
      allow_archived: false,
      include_notes: false,
      include_writing_tasks: false,
      include_journal_stats: false,
      include_tags: true,
    }),
    apiClient.journals.journalLoadSettings({}),
    apiClient.tags.tagFind({
      allow_archived: false,
    }),
  ]);

  await openLatestBranch(request, apiClient, TRUNK_PATH, (today, userRefId) =>
    latestJournalPath(response.entries, today, userRefId),
  );

  return {
    entries: response.entries,
    journalSettings: journalSettingsResponse,
    allTags: allTags.tags,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "journals";
const TRUNK_PATH = "/app/workspace/apps/journals";

/** Where the latest journal is, the user's own first. */
function latestJournalPath(
  entries: Array<JournalFindResultEntry>,
  today: ADate,
  userRefId: string,
): string | undefined {
  const latest = pickLatest(
    entries.map((entry) => ({
      entity: entry,
      period: entry.journal.period,
      rightNow: entry.journal.right_now,
    })),
    today,
    (entry) => entry.owner.ref_id === userRefId,
  );
  return latest === undefined
    ? undefined
    : `${TRUNK_PATH}/${latest.journal.ref_id}`;
}

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
});

export default function Journals() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  const topLevelInfo = useContext(TopLevelInfoContext);
  const today = topLevelInfo.today;

  const [{ tags: selectedTagsRefId }, setFilters] = useSectionFilters(
    PANEL_ID,
    FILTERS,
  );

  const entries = loaderData.entries.filter((entry) => {
    if (selectedTagsRefId.length === 0) {
      return true;
    }
    return entry.tags?.some((tag: Tag) =>
      selectedTagsRefId.includes(tag.ref_id),
    );
  });
  const filtered = selectedTagsRefId.length > 0;
  const items = entries.map((entry) => ({
    entity: entry,
    period: entry.journal.period,
    rightNow: entry.journal.right_now,
  }));

  // The periods asked for in the settings that have no journal for now yet,
  // to make one for. Not while the list is filtered, where they'd be noise.
  const missingNow = filtered
    ? []
    : loaderData.journalSettings.periods
        .filter(
          (period) =>
            !loaderData.entries.some(
              (entry) =>
                entry.journal.period === period &&
                periodHolds(period, entry.journal.right_now, today),
            ),
        )
        .map((period) => ({ period, date: today }));
  const tree = buildPeriodTree(items, missingNow, BY_YEAR_AND_MONTH);

  useOpenLatestBranch(
    latestJournalPath(loaderData.entries, today, topLevelInfo.user.ref_id),
  );

  return (
    <EntityPanel
      kind="trunk"
      key={"journals"}
      count={entries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="journals"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/journals/new",
            }),
            NavSingle({
              id: "journals-questions",
              text: "Questions",
              link: `/app/workspace/apps/journals/questions`,
              icon: <QuestionAnswerIcon />,
            }),
            NavSingle({
              text: "Settings",
              link: `/app/workspace/apps/journals/settings`,
              icon: <TuneIcon />,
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
        {entries.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no journals to show. You can create a new journal."
            newEntityLocations="/app/workspace/apps/journals/new"
            helpSubject={DocsHelpSubject.JOURNALS}
          />
        )}

        <PeriodTreeView
          id="journals-tree"
          nodes={tree}
          today={today}
          entityId={(entry) => `journal-${entry.journal.ref_id}`}
          entityLink={(entry) =>
            `/app/workspace/apps/journals/${entry.journal.ref_id}`
          }
          entityExtra={(entry) => (
            <UserLightChip
              user={entry.owner}
              currentUserRefId={topLevelInfo.user.ref_id}
            />
          )}
          createLink={(node) =>
            !filtered &&
            loaderData.journalSettings.periods.includes(node.period) &&
            node.start <= today &&
            today <= node.end
              ? `/app/workspace/apps/journals/new?initialPeriod=${node.period}&initialRightNow=${today}`
              : undefined
          }
        />
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the journals! Please try again!`,
});

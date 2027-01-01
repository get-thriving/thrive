import type {
  AspectSummary,
  Contact,
  InitiativeFindResultEntry,
  Tag,
} from "@jupiter/webapi-client";
import { DocsHelpSubject, WorkspaceFeature } from "@jupiter/webapi-client";
import ViewListIcon from "@mui/icons-material/ViewList";
import ViewTimelineIcon from "@mui/icons-material/ViewTimeline";
import { Fragment, useContext } from "react";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { z } from "zod";

import { InitiativeList } from "#/core/apps/initiatives/component/list";
import { InitiativeTimelineScale } from "#/core/apps/initiatives/component/timeline";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeTimeline } from "#/core/apps/initiatives/timeline";
import {
  computeAspectHierarchicalNameFromRoot,
  sortAspectsByTreeOrder,
} from "#/core/apps/life_plan/sub/aspects/root";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import {
  FilterFewOptionsCompact,
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { passesFilter } from "#/core/infra/section-filters";
import { basicShouldRevalidate } from "#/core/infra/should-revalidate";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [summaries, response, allTags, allContacts] = await Promise.all([
    apiClient.application.getSummaries({ include_aspects: true }),
    apiClient.initiatives.initiativeFind({
      allow_archived: false,
      include_measures: true,
      include_tags: true,
      include_life_plan: true,
      include_notes: false,
    }),
    apiClient.tags.tagFind({ allow_archived: false }),
    apiClient.contacts.contactFind({ allow_archived: false }),
  ]);
  return {
    entries: response.entries as Array<InitiativeFindResultEntry>,
    allAspects: (summaries.aspects ?? []) as Array<AspectSummary>,
    allTags: allTags.tags as Array<Tag>,
    allContacts: allContacts.contacts as Array<Contact>,
  };
}

enum View {
  TIMELINE_BY_ASPECT = "timeline-by-aspect",
  TIMELINE_BY_GOAL = "timeline-by-goal",
  TIMELINE = "timeline",
  LIST = "list",
}

const PANEL_ID = "initiatives";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  contacts: z.array(z.string()).default([]),
  view: z.nativeEnum(View),
});

// How many quarters can be named without running into each other.
const MAX_NAMES_BIG_SCREEN = 12;
const MAX_NAMES_SMALL_SCREEN = 5;

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function Initiatives() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();

  const hasLifePlan = isWorkspaceFeatureAvailable(
    topLevelInfo.workspace,
    WorkspaceFeature.LIFE_PLAN,
  );
  const [filters, setFilters] = useSectionFilters(PANEL_ID, FILTERS, {
    view: hasLifePlan ? View.TIMELINE_BY_ASPECT : View.TIMELINE,
  });
  const entries = sortInitiativesNaturally(loaderData.entries).filter(
    (entry) =>
      passesFilter(filters.tags, entry.tags) &&
      passesFilter(filters.contacts, entry.contacts),
  );
  const timeline = initiativeTimeline(
    entries.map((entry) => entry.initiative),
    topLevelInfo.today,
    isBigScreen ? MAX_NAMES_BIG_SCREEN : MAX_NAMES_SMALL_SCREEN,
  );
  const groups = groupsOf(
    // Without a life plan there is nothing to group by.
    hasLifePlan ? filters.view : View.LIST,
    entries,
    loaderData.allAspects,
  );

  return (
    <EntityPanel
      kind="trunk"
      key="initiatives"
      count={entries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="initiatives-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/initiatives/new",
            }),
            FilterFewOptionsCompact(
              "View",
              filters.view,
              [
                {
                  value: View.TIMELINE_BY_ASPECT,
                  text: "Timeline by Aspect",
                  icon: <ViewTimelineIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                {
                  value: View.TIMELINE_BY_GOAL,
                  text: "Timeline by Goal",
                  icon: <ViewTimelineIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                {
                  value: View.TIMELINE,
                  text: "Timeline",
                  icon: <ViewTimelineIcon />,
                },
                { value: View.LIST, text: "List", icon: <ViewListIcon /> },
              ],
              (view) => setFilters({ view }),
            ),
            FilterManyOptions(
              "Tags",
              loaderData.allTags.map((tag) => ({
                value: tag.ref_id,
                text: tag.name,
              })),
              filters.tags,
              (tags) => setFilters({ tags }),
            ),
            FilterManyOptions(
              "Contacts",
              loaderData.allContacts.map((contact) => ({
                value: contact.ref_id,
                text: contact.name,
              })),
              filters.contacts,
              (contacts) => setFilters({ contacts }),
            ),
          ]}
        />
      }
    >
      <NestingAwareBlock>
        {entries.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no initiatives to show. You can create a new initiative."
            newEntityLocations="/app/workspace/apps/initiatives/new"
            helpSubject={DocsHelpSubject.INITIATIVES}
          />
        )}
        {entries.length > 0 && filters.view !== View.LIST && (
          <InitiativeTimelineScale
            timeline={timeline}
            today={topLevelInfo.today}
          />
        )}
        {groups.map((group) => (
          <Fragment key={group.key}>
            {group.title !== null && (
              <StandardDivider title={group.title} size="large" />
            )}
            <InitiativeList
              entries={group.entries}
              today={topLevelInfo.today}
              timeline={filters.view === View.LIST ? undefined : timeline}
            />
          </Fragment>
        ))}
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the initiatives! Please try again!`,
});

interface Group {
  key: string;
  title: string | null;
  entries: InitiativeFindResultEntry[];
}

/** The initiatives in the groups of a view, without those that have none. */
function groupsOf(
  view: View,
  entries: InitiativeFindResultEntry[],
  aspects: AspectSummary[],
): Group[] {
  let groups: Group[];
  switch (view) {
    case View.TIMELINE_BY_ASPECT: {
      const byRefId = new Map(aspects.map((it) => [it.ref_id, it]));
      groups = sortAspectsByTreeOrder(aspects).map((aspect) => ({
        key: aspect.ref_id,
        title: computeAspectHierarchicalNameFromRoot(aspect, byRefId),
        entries: entries.filter(
          ({ initiative }) => initiative.aspect_ref_id === aspect.ref_id,
        ),
      }));
      break;
    }
    case View.TIMELINE_BY_GOAL: {
      const goals = new Map(
        entries.flatMap(({ goal }) => (goal ? [[goal.ref_id, goal]] : [])),
      );
      groups = [...goals.values()]
        .sort((a, b) => a.name.localeCompare(b.name))
        .map((goal) => ({
          key: goal.ref_id,
          title: goal.name as string,
          entries: entries.filter((it) => it.goal?.ref_id === goal.ref_id),
        }));
      groups.push({
        key: "no-goal",
        title: "No Goal",
        entries: entries.filter((it) => !it.goal),
      });
      break;
    }
    case View.TIMELINE:
    case View.LIST:
      groups = [{ key: "all", title: null, entries }];
  }
  return groups.filter((group) => group.entries.length > 0);
}

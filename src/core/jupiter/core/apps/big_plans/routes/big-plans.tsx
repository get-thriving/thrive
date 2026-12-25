import { z } from "zod";
import type {
  AspectSummary,
  BigPlan,
  BigPlanFindResultEntry,
  Contact,
  Goal,
  BigPlanMilestone,
  BigPlanStats,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import { WorkspaceFeature, DocsHelpSubject } from "@jupiter/webapi-client";
import ViewListIcon from "@mui/icons-material/ViewList";
import ViewTimelineIcon from "@mui/icons-material/ViewTimeline";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { DateTime } from "luxon";
import { Fragment, useContext } from "react";

import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import {
  computeAspectHierarchicalNameFromRoot,
  sortAspectsByTreeOrder,
  withForeignAspects,
} from "#/core/apps/life_plan/sub/aspects/root";
import {
  bigPlanFindEntryToParent,
  sortBigPlansNaturally,
} from "#/core/apps/big_plans/root";
import type { BigPlanParent } from "#/core/apps/big_plans/root";
import { BigPlanStack } from "#/core/apps/big_plans/component/stack";
import { BigPlanTimelineBigScreen } from "#/core/apps/big_plans/component/timeline-big-screen";
import { BigPlanTimelineSmallScreen } from "#/core/apps/big_plans/component/timeline-small-screen";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  FilterFewOptionsCompact,
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { basicShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [summaryResponse, response, allTags, allContacts] = await Promise.all([
    apiClient.application.getSummaries({
      include_aspects: true,
    }),
    apiClient.bigPlans.bigPlanFind({
      allow_archived: false,
      include_tags: true,
      include_life_plan: true,
      include_milestones: true,
      include_stats: true,
      include_inbox_tasks: false,
      include_notes: false,
    }),
    apiClient.tags.tagFind({
      allow_archived: false,
    }),
    apiClient.contacts.contactFind({
      allow_archived: false,
    }),
  ]);
  return {
    bigPlans: response.entries,
    allAspects: summaryResponse.aspects || undefined,
    allTags: allTags.tags as Array<Tag>,
    allContacts: allContacts.contacts as Array<Contact>,
  };
}

enum View {
  TIMELINE_BY_ASPECT_AND_GOAL = "timeline-by-aspect-and-goal",
  TIMELINE_BY_ASPECT = "timeline-by-aspect",
  TIMELINE = "timeline",
  LIST_BY_ASPECT_AND_GOAL = "list-by-aspect-and-goal",
  LIST_BY_ASPECT = "list-by-aspect",
  LIST = "list",
}

enum Grouping {
  BY_ASPECT_AND_GOAL = "by-aspect-and-goal",
  BY_ASPECT = "by-aspect",
  FLAT = "flat",
}

const VIEW_LAYOUT: Record<View, { grouping: Grouping; timeline: boolean }> = {
  [View.TIMELINE_BY_ASPECT_AND_GOAL]: {
    grouping: Grouping.BY_ASPECT_AND_GOAL,
    timeline: true,
  },
  [View.TIMELINE_BY_ASPECT]: { grouping: Grouping.BY_ASPECT, timeline: true },
  [View.TIMELINE]: { grouping: Grouping.FLAT, timeline: true },
  [View.LIST_BY_ASPECT_AND_GOAL]: {
    grouping: Grouping.BY_ASPECT_AND_GOAL,
    timeline: false,
  },
  [View.LIST_BY_ASPECT]: { grouping: Grouping.BY_ASPECT, timeline: false },
  [View.LIST]: { grouping: Grouping.FLAT, timeline: false },
};

const PANEL_ID = "big-plans";

const FILTERS = z.object({
  tags: z.array(z.string()).default([]),
  contacts: z.array(z.string()).default([]),
  view: z.nativeEnum(View),
});

export const shouldRevalidate: ShouldRevalidateFunction = basicShouldRevalidate;

export default function BigPlans() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const isBigScreen = useBigScreen();

  const topLevelInfo = useContext(TopLevelInfoContext);

  const lifePlanAvailable = isWorkspaceFeatureAvailable(
    topLevelInfo.workspace,
    WorkspaceFeature.LIFE_PLAN,
  );
  const initialView = lifePlanAvailable
    ? View.TIMELINE_BY_ASPECT
    : View.TIMELINE;

  const [
    {
      tags: selectedTagsRefId,
      contacts: selectedContactsRefId,
      view: selectedView,
    },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS, { view: initialView });

  const entriesByRefId = new Map<string, BigPlanParent>();
  for (const entry of loaderData.bigPlans as Array<BigPlanFindResultEntry>) {
    entriesByRefId.set(entry.big_plan.ref_id, bigPlanFindEntryToParent(entry));
  }

  const sortedBigPlans = sortBigPlansNaturally(
    (loaderData.bigPlans as Array<BigPlanFindResultEntry>).map(
      (b) => b.big_plan,
    ),
  ).filter((bp) => {
    const entry = entriesByRefId.get(bp.ref_id);
    const tagsOk =
      selectedTagsRefId.length === 0 ||
      entry?.tags?.some((tag: Tag) => selectedTagsRefId.includes(tag.ref_id));
    const contactsOk =
      selectedContactsRefId.length === 0 ||
      entry?.contacts?.some((contact: Contact) =>
        selectedContactsRefId.includes(contact.ref_id),
      );
    return tagsOk && contactsOk;
  });

  const thisYear = DateTime.local({ zone: topLevelInfo.user.timezone }).startOf(
    "year",
  );

  // Shared big plans may be under aspects of another workspace.
  const aspectsForGrouping = withForeignAspects(
    loaderData.allAspects || [],
    (loaderData.bigPlans as Array<BigPlanFindResultEntry>).map(
      (entry) => entry.aspect,
    ),
  );
  const sortedAspects = sortAspectsByTreeOrder(aspectsForGrouping);
  const allAspectsByRefId = new Map(
    aspectsForGrouping.map((aspect) => [aspect.ref_id, aspect]),
  );
  const bigPlanMilestonesByRefId = new Map<string, BigPlanMilestone[]>(
    (loaderData.bigPlans as Array<BigPlanFindResultEntry>).map((b) => [
      b.big_plan.ref_id,
      b.milestones!,
    ]),
  );
  const bigPlanStatsByRefId = new Map<string, BigPlanStats>(
    (loaderData.bigPlans as Array<BigPlanFindResultEntry>).map((b) => [
      b.big_plan.ref_id,
      b.stats!,
    ]),
  );
  const ownersByBigPlanRefId = new Map<string, UserLight>(
    (loaderData.bigPlans as Array<BigPlanFindResultEntry>).map((b) => [
      b.big_plan.ref_id,
      b.owner,
    ]),
  );

  const layout = VIEW_LAYOUT[selectedView];
  // Without a life plan there are no aspects to group by.
  const grouping = lifePlanAvailable ? layout.grouping : Grouping.FLAT;
  const shown: ShownProps = {
    timeline: layout.timeline,
    isBigScreen,
    topLevelInfo,
    thisYear,
    bigPlanMilestonesByRefId,
    bigPlanStatsByRefId,
    entriesByRefId,
    ownersByBigPlanRefId,
  };
  const plansUnder = (aspect: AspectSummary) =>
    sortedBigPlans.filter(
      (bp) => entriesByRefId.get(bp.ref_id)?.aspect?.ref_id === aspect.ref_id,
    );

  return (
    <EntityPanel
      kind="trunk"
      key={"big-plans"}
      count={sortedBigPlans.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="big-plans-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/big-plans/new",
            }),
            FilterFewOptionsCompact(
              "View",
              selectedView,
              [
                {
                  value: View.TIMELINE_BY_ASPECT_AND_GOAL,
                  text: "Timeline by Aspect & Goal",
                  icon: <ViewTimelineIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                {
                  value: View.TIMELINE_BY_ASPECT,
                  text: "Timeline by Aspect",
                  icon: <ViewTimelineIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                {
                  value: View.TIMELINE,
                  text: "Timeline",
                  icon: <ViewTimelineIcon />,
                },
                {
                  value: View.LIST_BY_ASPECT_AND_GOAL,
                  text: "List by Aspect & Goal",
                  icon: <ViewListIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                {
                  value: View.LIST_BY_ASPECT,
                  text: "List by Aspect",
                  icon: <ViewListIcon />,
                  gatedOn: WorkspaceFeature.LIFE_PLAN,
                },
                { value: View.LIST, text: "List", icon: <ViewListIcon /> },
              ],
              (selected) => setFilters({ view: selected }),
            ),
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
        {sortedBigPlans.length === 0 && (
          <EntityNoNothingCard
            title="You Have To Start Somewhere"
            message="There are no big plans to show. You can create a new big plan."
            newEntityLocations="/app/workspace/apps/big-plans/new"
            helpSubject={DocsHelpSubject.BIG_PLANS}
          />
        )}

        {sortedBigPlans.length > 0 && grouping === Grouping.FLAT && (
          <BigPlansShown {...shown} bigPlans={sortedBigPlans} />
        )}

        {sortedBigPlans.length > 0 &&
          grouping === Grouping.BY_ASPECT &&
          sortedAspects.map((aspect) => {
            const aspectBigPlans = plansUnder(aspect);
            if (aspectBigPlans.length === 0) {
              return null;
            }
            return (
              <BigPlansShown
                key={aspect.ref_id}
                {...shown}
                label={{
                  title: computeAspectHierarchicalNameFromRoot(
                    aspect,
                    allAspectsByRefId,
                  ),
                  size: "large",
                }}
                bigPlans={aspectBigPlans}
              />
            );
          })}

        {sortedBigPlans.length > 0 &&
          grouping === Grouping.BY_ASPECT_AND_GOAL &&
          sortedAspects.map((aspect) => {
            const aspectBigPlans = plansUnder(aspect);
            if (aspectBigPlans.length === 0) {
              return null;
            }
            return (
              <Fragment key={aspect.ref_id}>
                <StandardDivider
                  title={computeAspectHierarchicalNameFromRoot(
                    aspect,
                    allAspectsByRefId,
                  )}
                  size="large"
                />
                {byGoal(aspectBigPlans, entriesByRefId).map(
                  ({ goal, bigPlans }) => (
                    <BigPlansShown
                      key={goal?.ref_id ?? "no-goal"}
                      {...shown}
                      label={{ title: goal?.name ?? "No Goal", size: "medium" }}
                      bigPlans={bigPlans}
                    />
                  ),
                )}
              </Fragment>
            );
          })}
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the big plans! Please try again!`,
});

/** The big plans under each of their goals, by name, then those under none. */
function byGoal(
  bigPlans: Array<BigPlan>,
  entriesByRefId: Map<string, BigPlanParent>,
): Array<{ goal: Goal | null; bigPlans: Array<BigPlan> }> {
  const goalsByRefId = new Map<string, Goal>();
  for (const bp of bigPlans) {
    const goal = entriesByRefId.get(bp.ref_id)?.goal;
    if (goal) {
      goalsByRefId.set(goal.ref_id, goal);
    }
  }
  const goalOf = (bp: BigPlan) => entriesByRefId.get(bp.ref_id)?.goal;
  const groups: Array<{ goal: Goal | null; bigPlans: Array<BigPlan> }> =
    Array.from(goalsByRefId.values())
      .sort((a, b) => a.name.localeCompare(b.name))
      .map((goal) => ({
        goal,
        bigPlans: bigPlans.filter((bp) => goalOf(bp)?.ref_id === goal.ref_id),
      }));
  const noGoal = bigPlans.filter((bp) => !goalOf(bp));
  if (noGoal.length > 0) {
    groups.push({ goal: null, bigPlans: noGoal });
  }
  return groups;
}

interface ShownProps {
  timeline: boolean;
  isBigScreen: boolean;
  topLevelInfo: React.ContextType<typeof TopLevelInfoContext>;
  thisYear: DateTime;
  bigPlanMilestonesByRefId: Map<string, Array<BigPlanMilestone>>;
  bigPlanStatsByRefId: Map<string, BigPlanStats>;
  entriesByRefId: Map<string, BigPlanParent>;
  ownersByBigPlanRefId: Map<string, UserLight>;
}

interface BigPlansShownProps extends ShownProps {
  bigPlans: Array<BigPlan>;
  label?: { title: string; size: "large" | "medium" };
}

/** Some big plans, on a timeline or as a list, under a label if given. */
function BigPlansShown(props: BigPlansShownProps) {
  if (!props.timeline) {
    // A list's label is always a large one.
    return (
      <BigPlanStack
        topLevelInfo={props.topLevelInfo}
        label={props.label?.title}
        bigPlans={props.bigPlans}
        bigPlanMilestonesByRefId={props.bigPlanMilestonesByRefId}
        bigPlanStatsByRefId={props.bigPlanStatsByRefId}
        entriesByRefId={props.entriesByRefId}
        showOptions={{
          showDonePct: true,
          showMilestonesLeft: true,
          showLifePlan: true,
          showEisen: true,
          showDifficulty: true,
          showActionableDate: true,
          showDueDate: true,
          showHandleMarkDone: false,
          showHandleMarkNotDone: false,
        }}
      />
    );
  }

  const timeline = {
    today: props.topLevelInfo.today,
    thisYear: props.thisYear,
    bigPlans: props.bigPlans,
    bigPlanMilestonesByRefId: props.bigPlanMilestonesByRefId,
    bigPlanStatsByRefId: props.bigPlanStatsByRefId,
    ownersByBigPlanRefId: props.ownersByBigPlanRefId,
    currentUserRefId: props.topLevelInfo.user.ref_id,
    dateMarkers: [
      { date: props.topLevelInfo.today, color: "red", label: "Today" },
    ],
  };
  return (
    <>
      {props.label && (
        <StandardDivider title={props.label.title} size={props.label.size} />
      )}
      {props.isBigScreen ? (
        <BigPlanTimelineBigScreen
          {...timeline}
          entriesByRefId={props.entriesByRefId}
        />
      ) : (
        <BigPlanTimelineSmallScreen {...timeline} />
      )}
    </>
  );
}

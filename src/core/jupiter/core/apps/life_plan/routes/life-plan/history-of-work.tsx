import type {
  BigPlan,
  BigPlanFindResultEntry,
  Chore,
  ChoreFindResultEntry,
  GoalSummary,
  Habit,
  RecurringTaskPeriod,
  HabitFindResultEntry,
  Initiative,
  AspectSummary,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { Link } from "react-router";
import { DateTime } from "luxon";
import { useContext, type PropsWithChildren } from "react";
import { z } from "zod";
import { Box, styled } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { sortAspectsByTreeOrder } from "#/core/apps/life_plan/sub/aspects/root";
import {
  computeGoalHierarchicalNameFromRoot,
  sortGoalsNaturally,
} from "#/core/apps/life_plan/sub/goals/root";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { BigPlanStatusTag } from "#/core/apps/big_plans/component/status-tag";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { PeriodTag } from "#/core/common/component/period-tag";
import { makeBranchErrorBoundary } from "#/core/infra/component/error-boundary";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { SectionCard } from "#/core/infra/component/section-card";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import {
  FilterFewOptionsCompact,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";

const ParamsSchema = z.object({});

// Which of the work is shown: what is under a goal, what is under none, or both.
enum GoalsShown {
  ALL = "all",
  WITH_GOAL = "with-goal",
  NO_GOAL = "no-goal",
}

const PANEL_ID = "life-plan-history-of-work";

const FILTERS = z.object({
  goals: z.nativeEnum(GoalsShown).default(GoalsShown.ALL),
});

export const handle = {
  displayType: DisplayType.BRANCH,
  strata: { size: "B" } satisfies StrataHandle,
  label: "History of work",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const summaryResponse = await apiClient.application.getSummaries({
    include_workspace: true,
    include_aspects: true,
    include_goals: true,
  });

  const workspace = summaryResponse.workspace;

  const [
    initiativesResponse,
    bigPlansResponse,
    habitsResponse,
    choresResponse,
  ] = await Promise.all([
    workspace &&
    isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.INITIATIVES)
      ? apiClient.initiatives.initiativeFind({
          allow_archived: true,
          include_measures: false,
          include_tags: false,
          include_life_plan: false,
          include_notes: false,
        })
      : null,
    workspace &&
    isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.BIG_PLANS)
      ? apiClient.bigPlans.bigPlanFind({
          allow_archived: true,
          include_tags: false,
          include_life_plan: true,
          include_milestones: false,
          include_stats: false,
          include_inbox_tasks: false,
          include_notes: false,
        })
      : null,
    workspace && isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.HABITS)
      ? apiClient.habits.habitFind({
          allow_archived: true,
          include_tags: false,
          include_notes: false,
          include_life_plan: true,
          include_inbox_tasks: false,
        })
      : null,
    workspace && isWorkspaceFeatureAvailable(workspace, WorkspaceFeature.CHORES)
      ? apiClient.chores.choreFind({
          allow_archived: true,
          include_tags: false,
          include_life_plan: true,
          include_inbox_tasks: false,
          include_notes: false,
        })
      : null,
  ]);

  return {
    aspects: (summaryResponse.aspects ?? []) as AspectSummary[],
    goals: (summaryResponse.goals ?? []) as GoalSummary[],
    initiativeEntries: initiativesResponse?.entries ?? [],
    bigPlanEntries: (bigPlansResponse?.entries ??
      []) as BigPlanFindResultEntry[],
    habitEntries: (habitsResponse?.entries ?? []) as HabitFindResultEntry[],
    choreEntries: (choresResponse?.entries ?? []) as ChoreFindResultEntry[],
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function LifePlanHistoryOfWork() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const [{ goals: goalsShown }, setFilters] = useSectionFilters(
    PANEL_ID,
    FILTERS,
  );
  const showGoals = goalsShown !== GoalsShown.NO_GOAL;
  const showNoGoal = goalsShown !== GoalsShown.WITH_GOAL;

  const sortedAspects = sortAspectsByTreeOrder(loaderData.aspects);

  const sortedGoals = sortGoalsNaturally(loaderData.goals);
  const goalsByRefId = new Map(sortedGoals.map((g) => [g.ref_id, g]));

  const allInitiatives = sortInitiativesNaturally(
    loaderData.initiativeEntries,
  ).map((e) => e.initiative);
  const allBigPlans = loaderData.bigPlanEntries.map((e) => e.big_plan);
  const allHabits = loaderData.habitEntries.map((e) => e.habit);
  const allChores = loaderData.choreEntries.map((e) => e.chore);

  function workOf(aspectRefId: string, goalRefId: string | null) {
    const isUnder = (work: {
      aspect_ref_id: string;
      goal_ref_id?: string | null;
    }) =>
      work.aspect_ref_id === aspectRefId &&
      (work.goal_ref_id ?? null) === goalRefId;
    return {
      initiatives: allInitiatives.filter(isUnder),
      habits: allHabits.filter(isUnder),
      chores: allChores.filter(isUnder),
      bigPlans: allBigPlans.filter(isUnder),
    };
  }

  return (
    <EntityPanel
      kind="branch"
      key={"life-plan/history-of-work"}
      returnLocation="/app/workspace/apps/life-plan"
      inputsEnabled={true}
      actions={
        <SectionActions
          id="history-of-work"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            FilterFewOptionsCompact(
              "Goals",
              goalsShown,
              [
                { value: GoalsShown.ALL, text: "All Work" },
                { value: GoalsShown.WITH_GOAL, text: "With A Goal" },
                { value: GoalsShown.NO_GOAL, text: "No Goal" },
              ],
              (goals) => setFilters({ goals }),
            ),
          ]}
        />
      }
    >
      <SectionCard id="history-of-work" title="History of Work">
        {sortedAspects.map((aspect) => {
          const aspectGoals = sortedGoals.filter(
            (g) => g.aspect_ref_id === aspect.ref_id,
          );

          return (
            <Box key={`aspect-${aspect.ref_id}`}>
              <StandardDivider title={String(aspect.name)} size="large" />

              {(showGoals ? aspectGoals : []).map((goal) => {
                const work = workOf(aspect.ref_id, goal.ref_id);
                if (
                  work.initiatives.length === 0 &&
                  work.habits.length === 0 &&
                  work.chores.length === 0 &&
                  work.bigPlans.length === 0
                ) {
                  return null;
                }

                return (
                  <WorkUnder
                    key={`aspect-${aspect.ref_id}-goal-${goal.ref_id}`}
                    title={`🎯 ${computeGoalHierarchicalNameFromRoot(goal, goalsByRefId)}`}
                    {...work}
                  />
                );
              })}

              {/* Always show a last "No Goal" entry */}
              {showNoGoal && (
                <WorkUnder
                  title="🚫 No Goal"
                  {...workOf(aspect.ref_id, null)}
                />
              )}
            </Box>
          );
        })}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/apps/life-plan",
  ParamsSchema,
  {
    notFound: () => `Could not find the history of work!`,
    error: () =>
      `There was an error loading the history of work! Please try again!`,
  },
);

// The work under a goal, or under none: its initiatives, which the rest may be a
// part of, its habits, its chores, and its big plans by the year they started, the
// latest first.
function WorkUnder(props: {
  title: string;
  initiatives: Initiative[];
  habits: Habit[];
  chores: Chore[];
  bigPlans: BigPlan[];
}) {
  const bigPlansByYear = new Map<number, BigPlan[]>();
  for (const bp of props.bigPlans) {
    const year = computeStartedYear(bp);
    bigPlansByYear.set(year, (bigPlansByYear.get(year) ?? []).concat(bp));
  }
  const years = [...bigPlansByYear.keys()].sort((a, b) => b - a);

  return (
    <Box>
      <StandardDivider title={props.title} size="medium" />

      {props.initiatives.length > 0 && (
        <>
          <StandardDivider title="🧭 Initiatives" size="small" />
          <DenseLinksContainer>
            {props.initiatives.map((it) => (
              <DenseLinksItem key={`initiative-${it.ref_id}`} wide>
                <DenseSingleLineLink
                  to={`/app/workspace/apps/initiatives/${it.ref_id}`}
                >
                  <EntityNameComponent name={it.name} />
                  <InitiativeMetaText>
                    {initiativeDatesName(it.start_date, it.end_date)}
                  </InitiativeMetaText>
                </DenseSingleLineLink>
              </DenseLinksItem>
            ))}
          </DenseLinksContainer>
        </>
      )}

      {props.habits.length > 0 && (
        <>
          <StandardDivider title="💪 Habits" size="small" />
          <DenseLinksContainer>
            {props.habits.map((h) => (
              <PeriodicWorkLink
                key={`habit-${h.ref_id}`}
                to={`/app/workspace/apps/habits/habits/${h.ref_id}`}
                period={h.gen_params.period}
                name={h.name}
              />
            ))}
          </DenseLinksContainer>
        </>
      )}

      {props.chores.length > 0 && (
        <>
          <StandardDivider title="♻️ Chores" size="small" />
          <DenseLinksContainer>
            {props.chores.map((c) => (
              <PeriodicWorkLink
                key={`chore-${c.ref_id}`}
                to={`/app/workspace/apps/chores/chores/${c.ref_id}`}
                period={c.gen_params.period}
                name={c.name}
              />
            ))}
          </DenseLinksContainer>
        </>
      )}

      {years.map((year) => (
        <Box key={`year-${year}`}>
          <StandardDivider
            title={`🌍 Big Plans in ${String(year)}`}
            size="small"
          />
          <DenseLinksContainer>
            {bigPlansByYear.get(year)!.map((bp) => (
              <DenseLinksItem key={`big-plan-${bp.ref_id}`}>
                <DenseSingleLineLink
                  to={`/app/workspace/apps/big-plans/${bp.ref_id}`}
                >
                  <BigPlanStatusTag status={bp.status} format="icon" />
                  <EntityNameComponent name={bp.name} />
                </DenseSingleLineLink>
              </DenseLinksItem>
            ))}
          </DenseLinksContainer>
        </Box>
      ))}
    </Box>
  );
}

function PeriodicWorkLink(props: {
  to: string;
  period: RecurringTaskPeriod;
  name: string;
}) {
  return (
    <DenseLinksItem>
      <DenseSingleLineLink to={props.to}>
        <span style={{ flexShrink: 0 }}>
          <PeriodTag period={props.period} />
        </span>
        <Box
          sx={{
            overflow: "hidden",
            textOverflow: "ellipsis",
            whiteSpace: "nowrap",
            minWidth: 0,
          }}
        >
          <EntityNameComponent name={props.name} />
        </Box>
      </DenseSingleLineLink>
    </DenseLinksItem>
  );
}

function computeStartedYear(bp: BigPlan): number {
  const ts = bp.working_time ?? bp.actionable_date ?? bp.created_time;
  const dt = DateTime.fromISO(String(ts));
  if (!dt.isValid) {
    throw new Error(`Invalid date: ${ts}`);
  }
  return dt.year;
}

function DenseLinksContainer(props: PropsWithChildren) {
  return (
    <Box
      sx={{
        display: "flex",
        flexWrap: "wrap",
        columnGap: 1,
        rowGap: 0.5,
        paddingBottom: "1rem",
      }}
    >
      {props.children}
    </Box>
  );
}

function DenseLinksItem(props: PropsWithChildren<{ wide?: boolean }>) {
  const isBigScreen = useBigScreen();

  return (
    <Box
      sx={{
        flexBasis: !isBigScreen ? "100%" : props.wide ? "auto" : "18%",
        flexGrow: 0,
        flexShrink: 0,
        minWidth: 0,
      }}
    >
      {props.children}
    </Box>
  );
}

const DenseSingleLineLink = styled(Link)(({ theme }) => ({
  display: "flex",
  alignItems: "center",
  gap: "0.25rem",
  textDecoration: "none",
  color: theme.palette.info.dark,
  ":visited": {
    color: theme.palette.info.dark,
  },
  overflow: "hidden",
  whiteSpace: "nowrap",
  minWidth: 0,
}));

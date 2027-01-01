import {
  ADate,
  ChapterSummary,
  CollaborationInviteEntry,
  CollaborationRequestEntry,
  InboxTask,
  LifePlan,
  MOTD,
  Note,
  Timezone,
  TimePlanActivityDoneness,
  BigPlan,
  TodoTask,
  TimePlanActivity,
  TimePlan,
  CalendarEventsEntries,
  RecurringTaskPeriod,
  Habit,
  HabitStack,
  Chore,
  ChoreStack,
  HabitStreakMark,
  UserScoreOverview,
  UserStreakHistory,
  UserStreakOverview,
  UserScoreHistory,
  BigPlanStats,
  Vision,
  WidgetType,
  WorkspaceFeature,
  UserFeature,
  WidgetGeometry,
  BigPlanMilestone,
  AspectSummary,
} from "@jupiter/webapi-client";
import {
  Box,
  Card,
  CardHeader,
  CardContent,
  CardActions,
  Button,
  Typography,
} from "@mui/material";
import { DateTime } from "luxon";
import { PropsWithChildren } from "react";
import { Link } from "react-router";

import {
  InboxTaskParent,
  InboxTaskOptimisticState,
} from "#/core/common/sub/inbox_tasks/root";
import type { StreakInactivePeriodRange } from "#/core/apps/habits/streak-calendar";
import type { InitiativesForHome } from "#/core/apps/initiatives/load-for-home.server";
import type { HomeWidgetProperties } from "#/core/home/sub/widget/root";
import {
  isWidgetDimensionFlex,
  isWidgetDimensionKSized,
  widgetDimensionRows,
  widgetTypeName,
} from "#/core/home/sub/widget/root";
import { workspaceFeatureName, userFeatureName } from "#/core/features";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { TopLevelInfo } from "#/core/infra/top-level-context";

const WIDGET_HEIGHT_IN_REM_BASE = 14;

interface HabitStreakEntry {
  habit: Habit;
  streakMarks: HabitStreakMark[];
  streakInactivePeriods: StreakInactivePeriodRange[];
}

interface BigPlanEntry {
  bigPlan: BigPlan;
  stats: BigPlanStats;
  milestones: BigPlanMilestone[];
}

export interface WidgetProps {
  rightNow: DateTime;
  timezone: Timezone;
  topLevelInfo: TopLevelInfo;
  motd?: MOTD;
  habitTasks?: {
    habits: Habit[];
    habitInboxTasks: InboxTask[];
    habitEntriesByRefId: { [key: string]: InboxTaskParent };
    optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
    onCardMarkDone: (it: InboxTask) => void;
    onCardMarkNotDone: (it: InboxTask) => void;
  };
  choreTasks?: {
    choreInboxTasks: InboxTask[];
    choreEntriesByRefId: { [key: string]: InboxTaskParent };
    optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
    onCardMarkDone: (it: InboxTask) => void;
    onCardMarkNotDone: (it: InboxTask) => void;
  };
  todoTasks?: {
    todoInboxTasks: InboxTask[];
    todoEntriesByRefId: { [key: string]: InboxTaskParent };
    optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
    onCardMarkDone: (it: InboxTask) => void;
    onCardMarkNotDone: (it: InboxTask) => void;
  };
  personTasks?: {
    personInboxTasks: InboxTask[];
    personEntriesByRefId: { [key: string]: InboxTaskParent };
    optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
    onCardMarkDone: (it: InboxTask) => void;
    onCardMarkNotDone: (it: InboxTask) => void;
  };
  habitStreak?: {
    earliestDate: ADate;
    latestDate: ADate;
    currentToday: ADate;
    entries: HabitStreakEntry[];
    noLabel?: boolean;
    label?: string;
    showNav?: boolean;
    getNavUrl?: (earliestDate: ADate, latestDate: ADate) => string;
  };
  keyBigPlans?: {
    bigPlans: BigPlanEntry[];
  };
  initiatives?: InitiativesForHome;
  calendar?: {
    period: RecurringTaskPeriod;
    periodStartDate: ADate;
    periodEndDate: ADate;
    entries: CalendarEventsEntries;
  };
  timePlans?: {
    timePlanForToday?: {
      timePlan: TimePlan;
      activities: TimePlanActivity[];
      targetInboxTasks: InboxTask[];
      targetBigPlans: BigPlan[];
      targetTodoTasks: TodoTask[];
      targetHabits: Habit[];
      targetHabitStacks?: HabitStack[];
      targetChoreStacks?: ChoreStack[];
      targetChores: Chore[];
      activityDoneness: Record<string, TimePlanActivityDoneness>;
    };
    timePlanForWeek?: {
      timePlan: TimePlan;
      activities: TimePlanActivity[];
      targetInboxTasks: InboxTask[];
      targetBigPlans: BigPlan[];
      targetTodoTasks: TodoTask[];
      targetHabits: Habit[];
      targetHabitStacks?: HabitStack[];
      targetChoreStacks?: ChoreStack[];
      targetChores: Chore[];
      activityDoneness: Record<string, TimePlanActivityDoneness>;
    };
  };
  gamificationOverview?: UserScoreOverview;
  gamificationHistory?: UserScoreHistory;
  streakOverview?: UserStreakOverview;
  streakHistory?: UserStreakHistory;
  lifePlan?: LifePlan;
  activeVision?: { vision: Vision; note: Note };
  activeChapters?: ChapterSummary[];
  aspectsByRefId?: Record<string, AspectSummary>;
  collaboration?: {
    invites: CollaborationInviteEntry[];
    incomingRequests: CollaborationRequestEntry[];
    outgoingRequests: CollaborationRequestEntry[];
    inputsEnabled: boolean;
    onAcknowledgeInvite: (accessInviteRefId: string) => void;
    onCancelInvite: (accessInviteRefId: string) => void;
    onAcceptRequest: (accessRequestRefId: string) => void;
    onRejectRequest: (accessRequestRefId: string) => void;
  };
  geometry: WidgetGeometry;
  /** What the widget was configured with, for a widget placed on a home tab.
   * A widget shown anywhere else has none, and shows everything. */
  properties?: HomeWidgetProperties;
  /** Where the placed widget gets configured. */
  settingsLocation?: string;
}

export type WidgetPropsNoGeometry = Omit<WidgetProps, "geometry">;

interface WidgetContainerProps {
  geometry: WidgetGeometry;
}

export function WidgetContainer(
  props: PropsWithChildren<WidgetContainerProps>,
) {
  const isBigScreen = useBigScreen();
  let heightInRem;
  let minHeightInRem;
  let maxHeightInRem;
  if (isWidgetDimensionKSized(props.geometry.dimension)) {
    heightInRem = undefined;
    minHeightInRem = undefined;
    maxHeightInRem = undefined;
  } else {
    if (isWidgetDimensionFlex(props.geometry.dimension)) {
      heightInRem = undefined;
      minHeightInRem = `${WIDGET_HEIGHT_IN_REM_BASE}rem`;
      maxHeightInRem = `${widgetDimensionRows(props.geometry.dimension) * WIDGET_HEIGHT_IN_REM_BASE}rem`;
    } else {
      heightInRem = `${widgetDimensionRows(props.geometry.dimension) * WIDGET_HEIGHT_IN_REM_BASE}rem`;
      minHeightInRem = `${widgetDimensionRows(props.geometry.dimension) * WIDGET_HEIGHT_IN_REM_BASE}rem`;
      maxHeightInRem = `${widgetDimensionRows(props.geometry.dimension) * WIDGET_HEIGHT_IN_REM_BASE}rem`;
    }
  }
  return (
    <Box
      sx={{
        // On a small screen the widget takes the whole width it is given, by
        // stretching rather than by a calculated width: a `Stack` around it
        // takes its margins away, which the calculation counted on.
        width: isBigScreen ? "100%" : "auto",
        alignSelf: isBigScreen ? undefined : "stretch",
        // Without this a widget wider than its column drags the whole grid
        // (and the page) sideways instead of scrolling inside its own box.
        minWidth: 0,
        overflowX: "auto",
        height: heightInRem,
        minHeight: minHeightInRem,
        maxHeight: maxHeightInRem,
        border: (theme) => `2px dotted ${theme.palette.primary.main}`,
        borderRadius: "4px",
        margin: "0.2rem",
        padding: "0.4rem",
        overflowY: !isWidgetDimensionKSized(props.geometry.dimension)
          ? "scroll"
          : undefined,
      }}
    >
      {props.children}
    </Box>
  );
}

interface WidgetFeatureNotAvailableBannerProps {
  widgetType: WidgetType;
  missingWorkspaceFeatures: WorkspaceFeature[];
  missingUserFeatures: UserFeature[];
}

export function WidgetFeatureNotAvailableBanner(
  props: WidgetFeatureNotAvailableBannerProps,
) {
  const { widgetType, missingWorkspaceFeatures, missingUserFeatures } = props;

  const workspaceFeatureNames =
    missingWorkspaceFeatures.map(workspaceFeatureName);
  const userFeatureNames = missingUserFeatures.map(userFeatureName);

  const allFeatureNames = [...workspaceFeatureNames, ...userFeatureNames];
  const hasWorkspaceFeatures = missingWorkspaceFeatures.length > 0;
  const hasUserFeatures = missingUserFeatures.length > 0;

  return (
    <Card>
      <CardHeader title={`${widgetTypeName(widgetType)} Not Available`} />
      <CardContent>
        <Typography variant="body1">
          This widget requires the following features to be enabled:{" "}
          {allFeatureNames.join(", ")}
        </Typography>
      </CardContent>
      <CardActions>
        {hasWorkspaceFeatures && (
          <Button
            variant="contained"
            size="small"
            component={Link}
            to="/app/workspace/settings"
          >
            Enable Workspace Features
          </Button>
        )}
        {hasUserFeatures && (
          <Button
            variant="contained"
            size="small"
            component={Link}
            to="/app/workspace/account"
          >
            Enable User Features
          </Button>
        )}
      </CardActions>
    </Card>
  );
}

/**
 * Returns a deterministic random element from an array based on the given date.
 * The same date will always return the same element from the array.
 * @param array The array to select from
 * @param date The date to use as a seed
 * @returns A random element from the array
 */
export function getDeterministicRandomElement<T>(array: T[], date: ADate): T {
  if (array.length === 0) {
    throw new Error("Cannot select random element from empty array");
  }

  // A 32-bit FNV-1a hash of the day. A sum of its characters gave the same
  // pick to days that are the same digits in another order (06-15, 05-16).
  let hash = 0x811c9dc5;
  for (let i = 0; i < date.length; i++) {
    hash ^= date.charCodeAt(i);
    hash = Math.imul(hash, 0x01000193);
  }

  return array[(hash >>> 0) % array.length];
}

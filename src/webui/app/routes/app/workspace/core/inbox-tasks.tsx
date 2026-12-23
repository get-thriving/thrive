import type { DragStart, DropResult } from "@hello-pangea/dnd";
import { DragDropContext } from "@hello-pangea/dnd";
import type {
  InboxTask,
  InboxTaskFindResultEntry,
} from "@jupiter/webapi-client";
import {
  Eisen,
  InboxTaskStatus,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import {
  BIG_PLAN,
  CHORE,
  EMAIL_TASK,
  HABIT,
  JOURNAL,
  LIFE_PLAN_EVAL,
  METRIC,
  PERSON_CATCH_UP,
  PERSON_OCCASION,
  SLACK_TASK,
  TIME_PLAN,
  TODO_TASK,
  WORKING_MEM_CLEANUP,
  parentLinkNamespaceFromEntityLinkWire,
} from "@jupiter/core/common/sub/inbox_tasks/parent-link-namespace";
import FlareIcon from "@mui/icons-material/Flare";
import ViewKanbanIcon from "@mui/icons-material/ViewKanban";
import ViewListIcon from "@mui/icons-material/ViewList";
import { Box, Stack, Tab, Tabs, Typography, styled } from "@mui/material";
import Grid from "@mui/material/Grid";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { Link, useFetcher } from "react-router";
import { AnimatePresence } from "framer-motion";
import { Fragment, useContext, useState } from "react";
import { z } from "zod";
import { aDateToDate } from "@jupiter/core/common/adate";
import { eisenIcon, eisenName } from "@jupiter/core/common/eisen";
import { isWorkspaceFeatureAvailable } from "@jupiter/core/workspaces/root";
import {
  excludeInboxTasksAlreadyShown,
  filterInboxTasksForDisplay,
  inboxTaskFindEntryToParent,
  isInboxTaskCoreFieldEditable,
  sortInboxTasksByEisenAndDifficulty,
  sortInboxTasksByHabitStackThenEisenAndDifficulty,
  sortInboxTasksNaturally,
} from "#/core/common/sub/inbox_tasks/root";
import type {
  InboxTaskOptimisticState,
  InboxTaskParent,
} from "#/core/common/sub/inbox_tasks/root";
import { InboxTaskKanbanBoard as KanbanBoard } from "@jupiter/core/common/sub/inbox_tasks/component/kanban-board";
import {
  SmallScreenKanban as SharedSmallScreenKanban,
  SmallScreenKanbanByEisen as SharedSmallScreenKanbanByEisen,
} from "@jupiter/core/common/sub/inbox_tasks/component/small-screen-kanban";
import { InboxTaskStack } from "@jupiter/core/common/sub/inbox_tasks/component/stack";
import { InboxTasksNoNothingCard } from "@jupiter/core/common/sub/inbox_tasks/component/no-nothing-card";
import { InboxTasksNoTasksCard } from "@jupiter/core/common/sub/inbox_tasks/component/no-tasks-card";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import {
  FilterFewOptionsCompact,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { StandardDivider } from "@jupiter/core/infra/component/standard-divider";
import { TabPanel } from "@jupiter/core/infra/component/tab-panel";
import type { SomeErrorNoData } from "@jupiter/core/infra/action-result";
import {
  ActionableTime,
  actionableTimeToDateTime,
} from "@jupiter/core/infra/actionable-time";
import { useBigScreen } from "@jupiter/core/infra/component/use-big-screen";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import type { TopLevelInfo } from "@jupiter/core/infra/top-level-context";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { useSectionFilters } from "@jupiter/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "@jupiter/core/infra/strata/strata-trunk-label";

import { useServiceProperties } from "~/logic/config";

enum View {
  SWIFTVIEW = "swiftview",
  KANBAN_BY_EISEN = "kanban-by-eisen",
  KANBAN = "kanban",
  LIST = "list",
}

const EISENS = [
  Eisen.IMPORTANT_AND_URGENT,
  Eisen.URGENT,
  Eisen.IMPORTANT,
  Eisen.REGULAR,
];

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const response = await apiClient.inboxTasks.inboxTaskFind({
    allow_archived: false,
  });
  return {
    entries: response.entries,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

const PANEL_ID = "inbox-tasks";

// A link from before the view was spelled right still opens it.
const MISSPELLED_SWIFTVIEW = "siwiftview";

const FILTERS = z.object({
  view: z
    .union([
      z.literal(MISSPELLED_SWIFTVIEW).transform(() => View.SWIFTVIEW),
      z.nativeEnum(View),
    ])
    .default(View.SWIFTVIEW),
  actionableTime: z.nativeEnum(ActionableTime).default(ActionableTime.NOW),
});

export default function InboxTasks() {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const { entries } = useLoaderDataSafeForAnimation<typeof loader>();

  const serviceProperties = useServiceProperties();

  const isBigScreen = useBigScreen();

  const sortedInboxTasks = sortInboxTasksNaturally(
    entries.map((e) => e.inbox_task),
  );
  const inboxTasksByRefId: { [key: string]: InboxTask } = {};
  for (const entry of entries) {
    inboxTasksByRefId[entry.inbox_task.ref_id] = entry.inbox_task;
  }
  const entriesByRefId: { [key: string]: InboxTaskParent } = {};
  for (const entry of entries) {
    entriesByRefId[entry.inbox_task.ref_id] = {
      ...inboxTaskFindEntryToParent(entry),
      // Core inbox list: shared writers may view but not mutate.
      writeRequiresOwner: true,
    };
  }

  const filteredSortedInboxTasks = sortedInboxTasks;

  const [
    { view: selectedView, actionableTime: selectedActionableTime },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);

  const kanbanBoardMoveFetcher = useFetcher<SomeErrorNoData>();
  const [optimisticUpdates, setOptimisticUpdates] = useState<{
    [key: string]: InboxTaskOptimisticState;
  }>({});
  const [draggedInboxTaskId, setDraggedInboxTaskId] = useState<
    string | undefined
  >(undefined);

  function onDragStart(start: DragStart) {
    setDraggedInboxTaskId(start.draggableId);
  }

  function onDragEnd(result: DropResult) {
    setDraggedInboxTaskId(undefined);

    if (!result.destination) {
      return null;
    }

    const destination = result.destination.droppableId.split(":");

    const eisenSchema = z
      .nativeEnum(Eisen)
      .or(z.literal("undefined").transform((_) => undefined));
    const statusSchema = z.nativeEnum(InboxTaskStatus);

    const eisen = eisenSchema.parse(destination[1]);
    const status = statusSchema.parse(destination[2]);

    const inboxTask = inboxTasksByRefId[result.draggableId];
    const parent = entriesByRefId[result.draggableId];
    if (
      parent?.writeRequiresOwner === true &&
      parent.owner !== undefined &&
      parent.owner.ref_id !== topLevelInfo.user.ref_id
    ) {
      return null;
    }

    if (
      !isInboxTaskCoreFieldEditable(
        parentLinkNamespaceFromEntityLinkWire(inboxTask.owner),
      )
    ) {
      if (eisen && inboxTask.eisen !== eisen) {
        return null;
      }
    }

    setOptimisticUpdates((oldOptimisticUpdates) => {
      return {
        ...oldOptimisticUpdates,
        [result.draggableId]: {
          status: status,
          eisen: eisen,
        },
      };
    });

    if (
      isInboxTaskCoreFieldEditable(
        parentLinkNamespaceFromEntityLinkWire(inboxTask.owner),
      )
    ) {
      kanbanBoardMoveFetcher.submit(
        {
          id: result.draggableId,
          eisen: eisen?.toString() || "no-go",
          status: status,
        },
        {
          method: "post",
          action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
        },
      );
    } else {
      kanbanBoardMoveFetcher.submit(
        { id: result.draggableId, eisen: "no-go", status: status },
        {
          method: "post",
          action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
        },
      );
    }
  }

  function handleCardMarkDone(it: InboxTask) {
    const parent = entriesByRefId[it.ref_id];
    if (
      parent?.writeRequiresOwner === true &&
      parent.owner !== undefined &&
      parent.owner.ref_id !== topLevelInfo.user.ref_id
    ) {
      return;
    }

    setOptimisticUpdates((oldOptimisticUpdates) => {
      return {
        ...oldOptimisticUpdates,
        [it.ref_id]: {
          status: InboxTaskStatus.DONE,
          eisen: oldOptimisticUpdates[it.ref_id]?.eisen ?? it.eisen,
        },
      };
    });

    setTimeout(() => {
      kanbanBoardMoveFetcher.submit(
        {
          id: it.ref_id,
          status: InboxTaskStatus.DONE,
        },
        {
          method: "post",
          action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
        },
      );
    }, 0);
  }

  function handleCardMarkNotDone(it: InboxTask) {
    const parent = entriesByRefId[it.ref_id];
    if (
      parent?.writeRequiresOwner === true &&
      parent.owner !== undefined &&
      parent.owner.ref_id !== topLevelInfo.user.ref_id
    ) {
      return;
    }

    setOptimisticUpdates((oldOptimisticUpdates) => {
      return {
        ...oldOptimisticUpdates,
        [it.ref_id]: {
          status: InboxTaskStatus.NOT_DONE,
          eisen: oldOptimisticUpdates[it.ref_id]?.eisen ?? it.eisen,
        },
      };
    });

    setTimeout(() => {
      kanbanBoardMoveFetcher.submit(
        {
          id: it.ref_id,
          status: InboxTaskStatus.NOT_DONE,
        },
        {
          method: "post",
          action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
        },
      );
    }, 0);
  }

  const shouldDoAGc = figureOutIfGcIsRecommended(
    entries,
    optimisticUpdates,
    serviceProperties.inboxTasksToAskForGC,
  );

  return (
    <EntityPanel
      kind="trunk"
      key={"inbox-tasks"}
      count={filteredSortedInboxTasks.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="inbox-tasks-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            FilterFewOptionsCompact(
              "View",
              selectedView,
              [
                {
                  value: View.SWIFTVIEW,
                  text: "SwiftView",
                  icon: <FlareIcon />,
                },
                {
                  value: View.KANBAN_BY_EISEN,
                  text: "Kanban by Eisen",
                  icon: <ViewKanbanIcon />,
                },
                {
                  value: View.KANBAN,
                  text: "Kanban",
                  icon: <ViewKanbanIcon />,
                },
                { value: View.LIST, text: "List", icon: <ViewListIcon /> },
              ],
              (selected) => setFilters({ view: selected }),
            ),
            FilterFewOptionsCompact(
              "Actionable",
              selectedActionableTime,
              [
                {
                  value: ActionableTime.NOW,
                  text: "From Now",
                  icon: <FlareIcon />,
                },
                {
                  value: ActionableTime.ONE_WEEK,
                  text: "From One Week",
                  icon: <FlareIcon />,
                },
                {
                  value: ActionableTime.ONE_MONTH,
                  text: "From One Month",
                  icon: <FlareIcon />,
                },
              ],
              (selected) => setFilters({ actionableTime: selected }),
            ),
          ]}
        />
      }
    >
      <NestingAwareBlock>
        {shouldDoAGc && (
          <GCSection>
            There are quite a lot of finished inbox tasks. Consider doing a{" "}
            <Link to="/app/workspace/tools/gc">GC</Link> to decultter and speed
            things up.
          </GCSection>
        )}

        <>
          <GlobalError actionResult={kanbanBoardMoveFetcher.data} />
          <FieldError
            actionResult={kanbanBoardMoveFetcher.data}
            fieldName="/status"
          />
          <FieldError
            actionResult={kanbanBoardMoveFetcher.data}
            fieldName="/eisen"
          />
        </>

        {selectedView === View.SWIFTVIEW && (
          <SwiftView
            topLevelInfo={topLevelInfo}
            isBigScreen={isBigScreen}
            inboxTasks={filteredSortedInboxTasks}
            optimisticUpdates={optimisticUpdates}
            moreInfoByRefId={entriesByRefId}
            actionableTime={selectedActionableTime}
            onCardMarkDone={handleCardMarkDone}
            onCardMarkNotDone={handleCardMarkNotDone}
          />
        )}

        {selectedView === View.KANBAN_BY_EISEN && (
          <>
            {isBigScreen && (
              <DragDropContext onDragStart={onDragStart} onDragEnd={onDragEnd}>
                <BigScreenKanbanByEisen
                  topLevelInfo={topLevelInfo}
                  inboxTasks={filteredSortedInboxTasks}
                  optimisticUpdates={optimisticUpdates}
                  inboxTasksByRefId={inboxTasksByRefId}
                  moreInfoByRefId={entriesByRefId}
                  actionableTime={selectedActionableTime}
                  draggedInboxTaskId={draggedInboxTaskId}
                />
              </DragDropContext>
            )}

            {!isBigScreen && (
              <SharedSmallScreenKanbanByEisen
                topLevelInfo={topLevelInfo}
                inboxTasks={filteredSortedInboxTasks}
                optimisticUpdates={optimisticUpdates}
                moreInfoByRefId={entriesByRefId}
                actionableTime={selectedActionableTime}
                onCardMarkDone={handleCardMarkDone}
                onCardMarkNotDone={handleCardMarkNotDone}
                emptyParent="inbox task"
              />
            )}
          </>
        )}

        {selectedView === View.KANBAN && (
          <>
            {isBigScreen && (
              <DragDropContext onDragStart={onDragStart} onDragEnd={onDragEnd}>
                <BigScreenKanban
                  topLevelInfo={topLevelInfo}
                  inboxTasks={filteredSortedInboxTasks}
                  optimisticUpdates={optimisticUpdates}
                  inboxTasksByRefId={inboxTasksByRefId}
                  moreInfoByRefId={entriesByRefId}
                  actionableTime={selectedActionableTime}
                  draggedInboxTaskId={draggedInboxTaskId}
                />
              </DragDropContext>
            )}

            {!isBigScreen && (
              <SharedSmallScreenKanban
                topLevelInfo={topLevelInfo}
                inboxTasks={filteredSortedInboxTasks}
                optimisticUpdates={optimisticUpdates}
                moreInfoByRefId={entriesByRefId}
                actionableTime={selectedActionableTime}
                onCardMarkDone={handleCardMarkDone}
                onCardMarkNotDone={handleCardMarkNotDone}
                emptyParent="inbox task"
              />
            )}
          </>
        )}

        {selectedView === View.LIST && (
          <List
            topLevelInfo={topLevelInfo}
            inboxTasks={filteredSortedInboxTasks}
            optimisticUpdates={optimisticUpdates}
            moreInfoByRefId={entriesByRefId}
            onCardMarkDone={handleCardMarkDone}
            onCardMarkNotDone={handleCardMarkNotDone}
          />
        )}
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the inbox tasks! Please try again!`,
});

const GCSection = styled(Box)(({ theme }) => ({
  backgroundColor:
    theme.palette.mode === "dark"
      ? theme.palette.grey[900]
      : theme.palette.grey[100],
  color:
    theme.palette.mode === "dark"
      ? theme.palette.grey[300]
      : theme.palette.grey[900],
  padding: theme.spacing(1),
  borderRadius: theme.shape.borderRadius,
  "& a": {
    color:
      theme.palette.mode === "dark"
        ? theme.palette.grey[100]
        : theme.palette.primary.dark,
    fontWeight: 600,
  },
}));

interface SwiftViewProps {
  topLevelInfo: TopLevelInfo;
  isBigScreen: boolean;
  inboxTasks: Array<InboxTask>;
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
  moreInfoByRefId: { [key: string]: InboxTaskParent };
  actionableTime: ActionableTime;
  onCardMarkDone: (inboxTask: InboxTask) => void;
  onCardMarkNotDone: (inboxTask: InboxTask) => void;
}

function SwiftView(props: SwiftViewProps) {
  /** Standalone todo / big-plan inbox tasks plus integrations grouped under "Other Tasks". */
  const swiftViewRestSources = [
    BIG_PLAN,
    TODO_TASK,
    WORKING_MEM_CLEANUP,
    TIME_PLAN,
    JOURNAL,
    METRIC,
    LIFE_PLAN_EVAL,
    PERSON_OCCASION,
    PERSON_CATCH_UP,
    SLACK_TASK,
    EMAIL_TASK,
  ];

  const todayDate = aDateToDate(props.topLevelInfo.today);
  const endOfTheWeek = todayDate.endOf("week").endOf("day");
  const endOfTheMonth = todayDate.endOf("month").endOf("day");
  const endOfTheQuarter = todayDate.endOf("quarter").endOf("day");
  const endOfTheYear = todayDate.endOf("year").endOf("day");
  const startOfTomorrow = todayDate.plus({ days: 1 }).startOf("day");
  const startAfterWeek = endOfTheWeek.plus({ days: 1 }).startOf("day");
  const startAfterMonth = endOfTheMonth.plus({ days: 1 }).startOf("day");
  const startAfterQuarter = endOfTheQuarter.plus({ days: 1 }).startOf("day");
  const actionableTime = actionableTimeToDateTime(
    props.actionableTime,
    props.topLevelInfo.user.timezone,
  );

  const sortedInboxTasks = sortInboxTasksByEisenAndDifficulty(props.inboxTasks);

  const inboxTasksForHabitsDueToday =
    sortInboxTasksByHabitStackThenEisenAndDifficulty(
      filterInboxTasksForDisplay(
        sortedInboxTasks,
        props.moreInfoByRefId,
        props.optimisticUpdates,
        {
          allowSources: [HABIT],
          allowStatuses: [
            InboxTaskStatus.NOT_STARTED,
            InboxTaskStatus.IN_PROGRESS,
            InboxTaskStatus.BLOCKED,
          ],
          includeIfNoActionableDate: true,
          actionableDateEnd: actionableTime,
          dueDateEnd: aDateToDate(props.topLevelInfo.today),
          allowPeriodsIfHabit: [RecurringTaskPeriod.DAILY],
        },
      ),
      props.moreInfoByRefId,
    );

  const inboxTasksForHabitsDueThisWeek =
    sortInboxTasksByHabitStackThenEisenAndDifficulty(
      filterInboxTasksForDisplay(
        sortedInboxTasks,
        props.moreInfoByRefId,
        props.optimisticUpdates,
        {
          allowSources: [HABIT],
          allowStatuses: [
            InboxTaskStatus.NOT_STARTED,
            InboxTaskStatus.IN_PROGRESS,
            InboxTaskStatus.BLOCKED,
          ],
          includeIfNoActionableDate: true,
          actionableDateEnd: actionableTime,
          dueDateEnd: endOfTheWeek,
          allowPeriodsIfHabit: [RecurringTaskPeriod.WEEKLY],
        },
      ),
      props.moreInfoByRefId,
    );

  const inboxTasksForHabitsDueThisMonth =
    sortInboxTasksByHabitStackThenEisenAndDifficulty(
      filterInboxTasksForDisplay(
        sortedInboxTasks,
        props.moreInfoByRefId,
        props.optimisticUpdates,
        {
          allowSources: [HABIT],
          allowStatuses: [
            InboxTaskStatus.NOT_STARTED,
            InboxTaskStatus.IN_PROGRESS,
            InboxTaskStatus.BLOCKED,
          ],
          includeIfNoActionableDate: true,
          actionableDateEnd: actionableTime,
          dueDateEnd: endOfTheMonth,
          allowPeriodsIfHabit: [RecurringTaskPeriod.MONTHLY],
        },
      ),
      props.moreInfoByRefId,
    );

  const inboxTasksForHabitsDueThisQuarter =
    sortInboxTasksByHabitStackThenEisenAndDifficulty(
      filterInboxTasksForDisplay(
        sortedInboxTasks,
        props.moreInfoByRefId,
        props.optimisticUpdates,
        {
          allowSources: [HABIT],
          allowStatuses: [
            InboxTaskStatus.NOT_STARTED,
            InboxTaskStatus.IN_PROGRESS,
            InboxTaskStatus.BLOCKED,
          ],
          includeIfNoActionableDate: true,
          actionableDateEnd: actionableTime,
          dueDateEnd: endOfTheQuarter,
          allowPeriodsIfHabit: [RecurringTaskPeriod.QUARTERLY],
        },
      ),
      props.moreInfoByRefId,
    );

  const inboxTasksForHabitsDueThisYear =
    sortInboxTasksByHabitStackThenEisenAndDifficulty(
      filterInboxTasksForDisplay(
        sortedInboxTasks,
        props.moreInfoByRefId,
        props.optimisticUpdates,
        {
          allowSources: [HABIT],
          allowStatuses: [
            InboxTaskStatus.NOT_STARTED,
            InboxTaskStatus.IN_PROGRESS,
            InboxTaskStatus.BLOCKED,
          ],
          includeIfNoActionableDate: true,
          actionableDateEnd: actionableTime,
          includeIfNoDueDate: true,
          dueDateEnd: endOfTheYear,
          allowPeriodsIfHabit: [RecurringTaskPeriod.YEARLY],
        },
      ),
      props.moreInfoByRefId,
    );

  const inboxTasksForChoresDueToday = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: [CHORE],
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      dueDateEnd: aDateToDate(props.topLevelInfo.today),
      allowPeriodsIfChore: [RecurringTaskPeriod.DAILY],
    },
  );

  const inboxTasksForChoresDueThisWeek = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: [CHORE],
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      dueDateEnd: endOfTheWeek,
      allowPeriodsIfChore: [RecurringTaskPeriod.WEEKLY],
    },
  );

  const inboxTasksForChoresDueThisMonth = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: [CHORE],
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      dueDateEnd: endOfTheMonth,
      allowPeriodsIfChore: [RecurringTaskPeriod.MONTHLY],
    },
  );

  const inboxTasksForChoresDueThisQuarter = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: [CHORE],
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      dueDateEnd: endOfTheQuarter,
      allowPeriodsIfChore: [RecurringTaskPeriod.QUARTERLY],
    },
  );

  const inboxTasksForChoresDueThisYear = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: [CHORE],
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      includeIfNoDueDate: true,
      dueDateEnd: endOfTheYear,
      allowPeriodsIfChore: [RecurringTaskPeriod.YEARLY],
    },
  );

  const inboxTasksForRestsDueToday = filterInboxTasksForDisplay(
    sortedInboxTasks,
    props.moreInfoByRefId,
    props.optimisticUpdates,
    {
      allowSources: swiftViewRestSources,
      allowStatuses: [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.BLOCKED,
      ],
      includeIfNoActionableDate: true,
      actionableDateEnd: actionableTime,
      dueDateEnd: aDateToDate(props.topLevelInfo.today),
    },
  );

  const inboxTasksForRestsDueThisWeek = excludeInboxTasksAlreadyShown(
    filterInboxTasksForDisplay(
      sortedInboxTasks,
      props.moreInfoByRefId,
      props.optimisticUpdates,
      {
        allowSources: swiftViewRestSources,
        allowStatuses: [
          InboxTaskStatus.NOT_STARTED,
          InboxTaskStatus.IN_PROGRESS,
          InboxTaskStatus.BLOCKED,
        ],
        includeIfNoActionableDate: true,
        actionableDateEnd: actionableTime,
        dueDateStart: startOfTomorrow,
        dueDateEnd: endOfTheWeek,
      },
    ),
    inboxTasksForRestsDueToday,
  );

  const inboxTasksForRestsDueThisMonth = excludeInboxTasksAlreadyShown(
    filterInboxTasksForDisplay(
      sortedInboxTasks,
      props.moreInfoByRefId,
      props.optimisticUpdates,
      {
        allowSources: swiftViewRestSources,
        allowStatuses: [
          InboxTaskStatus.NOT_STARTED,
          InboxTaskStatus.IN_PROGRESS,
          InboxTaskStatus.BLOCKED,
        ],
        includeIfNoActionableDate: true,
        actionableDateEnd: actionableTime,
        dueDateStart: startAfterWeek,
        dueDateEnd: endOfTheMonth,
      },
    ),
    [...inboxTasksForRestsDueToday, ...inboxTasksForRestsDueThisWeek],
  );

  const inboxTasksForRestsDueThisQuarter = excludeInboxTasksAlreadyShown(
    filterInboxTasksForDisplay(
      sortedInboxTasks,
      props.moreInfoByRefId,
      props.optimisticUpdates,
      {
        allowSources: swiftViewRestSources,
        allowStatuses: [
          InboxTaskStatus.NOT_STARTED,
          InboxTaskStatus.IN_PROGRESS,
          InboxTaskStatus.BLOCKED,
        ],
        includeIfNoActionableDate: true,
        actionableDateEnd: actionableTime,
        dueDateStart: startAfterMonth,
        dueDateEnd: endOfTheQuarter,
      },
    ),
    [
      ...inboxTasksForRestsDueToday,
      ...inboxTasksForRestsDueThisWeek,
      ...inboxTasksForRestsDueThisMonth,
    ],
  );

  const inboxTasksForRestsDueThisYear = excludeInboxTasksAlreadyShown(
    filterInboxTasksForDisplay(
      sortedInboxTasks,
      props.moreInfoByRefId,
      props.optimisticUpdates,
      {
        allowSources: swiftViewRestSources,
        allowStatuses: [
          InboxTaskStatus.NOT_STARTED,
          InboxTaskStatus.IN_PROGRESS,
          InboxTaskStatus.BLOCKED,
        ],
        includeIfNoActionableDate: true,
        actionableDateEnd: actionableTime,
        includeIfNoDueDate: true,
        dueDateStart: startAfterQuarter,
        dueDateEnd: endOfTheYear,
      },
    ),
    [
      ...inboxTasksForRestsDueToday,
      ...inboxTasksForRestsDueThisWeek,
      ...inboxTasksForRestsDueThisMonth,
      ...inboxTasksForRestsDueThisQuarter,
    ],
  );

  const habitsStack = (
    <Stack>
      <AnimatePresence>
        <InboxTaskStack
          key="habit-due-today"
          topLevelInfo={props.topLevelInfo}
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due Today"
          inboxTasks={inboxTasksForHabitsDueToday}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="habit-due-this-week"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Week"
          inboxTasks={inboxTasksForHabitsDueThisWeek}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="habit-due-this-month"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Month"
          inboxTasks={inboxTasksForHabitsDueThisMonth}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="habit-due-this-quarter"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Quarter"
          inboxTasks={inboxTasksForHabitsDueThisQuarter}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="habit-due-this-year"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Year"
          inboxTasks={inboxTasksForHabitsDueThisYear}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />
      </AnimatePresence>
    </Stack>
  );

  const choresStack = (
    <Stack>
      <AnimatePresence>
        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="chore-due-today"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due Today"
          inboxTasks={inboxTasksForChoresDueToday}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="chore-due-this-week"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Week"
          inboxTasks={inboxTasksForChoresDueThisWeek}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="chore-due-this-month"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Month"
          inboxTasks={inboxTasksForChoresDueThisMonth}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="chore-due-this-quarter"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Quarter"
          inboxTasks={inboxTasksForChoresDueThisQuarter}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="chore-due-this-year"
          showOptions={{
            showStatus: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Year"
          inboxTasks={inboxTasksForChoresDueThisYear}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />
      </AnimatePresence>
    </Stack>
  );

  const restStack = (
    <Stack>
      <AnimatePresence>
        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="rest-due-today"
          showOptions={{
            showStatus: true,
            showSource: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due Today"
          inboxTasks={inboxTasksForRestsDueToday}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="rest-due-this-week"
          showOptions={{
            showStatus: true,
            showSource: true,
            showEisen: true,
            showDifficulty: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Week"
          inboxTasks={inboxTasksForRestsDueThisWeek}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="rest-due-this-month"
          showOptions={{
            showStatus: true,
            showSource: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Month"
          inboxTasks={inboxTasksForRestsDueThisMonth}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="rest-due-this-quarter"
          showOptions={{
            showStatus: true,
            showSource: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Quarter"
          inboxTasks={inboxTasksForRestsDueThisQuarter}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />

        <InboxTaskStack
          topLevelInfo={props.topLevelInfo}
          key="rest-due-this-year"
          showOptions={{
            showStatus: true,
            showSource: true,
            showEisen: true,
            showDifficulty: true,
            showDueDate: true,
            showParent: true,
            showHandleMarkDone: true,
            showHandleMarkNotDone: true,
          }}
          label="Due This Year"
          inboxTasks={inboxTasksForRestsDueThisYear}
          optimisticUpdates={props.optimisticUpdates}
          moreInfoByRefId={props.moreInfoByRefId}
          onCardMarkDone={props.onCardMarkDone}
          onCardMarkNotDone={props.onCardMarkNotDone}
        />
      </AnimatePresence>
    </Stack>
  );

  const noHabits =
    inboxTasksForHabitsDueToday.length === 0 &&
    inboxTasksForHabitsDueThisWeek.length === 0 &&
    inboxTasksForHabitsDueThisMonth.length === 0 &&
    inboxTasksForHabitsDueThisQuarter.length === 0 &&
    inboxTasksForHabitsDueThisYear.length === 0;
  const noChores =
    inboxTasksForChoresDueToday.length === 0 &&
    inboxTasksForChoresDueThisWeek.length === 0 &&
    inboxTasksForChoresDueThisMonth.length === 0 &&
    inboxTasksForChoresDueThisQuarter.length === 0 &&
    inboxTasksForChoresDueThisYear.length === 0;
  const noRests =
    inboxTasksForRestsDueToday.length === 0 &&
    inboxTasksForRestsDueThisWeek.length === 0 &&
    inboxTasksForRestsDueThisMonth.length === 0 &&
    inboxTasksForRestsDueThisQuarter.length === 0 &&
    inboxTasksForRestsDueThisYear.length === 0;
  const noNothing = noHabits && noChores && noRests;

  const noHabitsCard = (
    <InboxTasksNoTasksCard
      parent="habit"
      parentLabel="New Habit"
      parentNewLocations="/app/workspace/apps/habits/habits/new"
    />
  );
  const noChoresCard = (
    <InboxTasksNoTasksCard
      parent="chore"
      parentLabel="New Chore"
      parentNewLocations="/app/workspace/apps/chores/chores/new"
    />
  );
  const noRestsCard = <InboxTasksNoTasksCard parent="inbox task" />;
  const noNothingCard = (
    <InboxTasksNoNothingCard topLevelInfo={props.topLevelInfo} />
  );

  let initialSmallScreenSelectedTab = 0;
  if (!noHabits) {
    initialSmallScreenSelectedTab = 0;
  } else if (!noChores) {
    initialSmallScreenSelectedTab = 1;
  } else if (!noRests) {
    initialSmallScreenSelectedTab = 2;
  }

  const [smallScreenSelectedTab, setSmallScreenSelectedTab] = useState(
    initialSmallScreenSelectedTab,
  );

  if (noNothing) {
    return <>{noNothingCard}</>;
  }

  return (
    <Grid container spacing={2}>
      {props.isBigScreen && !noNothing && (
        <>
          {isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.HABITS,
          ) && (
            <Grid size={{ md: 4 }}>
              <Typography variant="h5">💪 Habits</Typography>
              {!noHabits && habitsStack}
              {noHabits && noHabitsCard}
            </Grid>
          )}

          {isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.CHORES,
          ) && (
            <Grid size={{ md: 4 }}>
              <Typography variant="h5">♻️ Chores</Typography>
              {!noChores && choresStack}
              {noChores && noChoresCard}
            </Grid>
          )}

          <Grid size={{ md: 4 }}>
            <Typography variant="h5">🌍 Other Tasks</Typography>
            {!noRests && restStack}
            {noRests && noRestsCard}
          </Grid>
        </>
      )}

      {!props.isBigScreen && !noNothing && (
        <Grid size={{ xs: 12 }}>
          <Tabs
            value={smallScreenSelectedTab}
            variant="fullWidth"
            onChange={(_, newValue) => setSmallScreenSelectedTab(newValue)}
          >
            <Tab icon={<p>💪</p>} iconPosition="top" label="Habits" />
            <Tab icon={<p>♻️</p>} iconPosition="top" label="Chores" />
            <Tab icon={<p>🌍</p>} iconPosition="top" label="Rest" />
          </Tabs>

          <TabPanel value={smallScreenSelectedTab} index={0}>
            {!noHabits && habitsStack}
            {noHabits && noHabitsCard}
          </TabPanel>

          <TabPanel value={smallScreenSelectedTab} index={1}>
            {!noChores && choresStack}
            {noChores && noChoresCard}
          </TabPanel>

          <TabPanel value={smallScreenSelectedTab} index={2}>
            {!noRests && restStack}
            {noRests && noRestsCard}
          </TabPanel>
        </Grid>
      )}
    </Grid>
  );
}

interface BigScreenKanbanByEisenProps {
  topLevelInfo: TopLevelInfo;
  inboxTasks: Array<InboxTask>;
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
  inboxTasksByRefId: { [key: string]: InboxTask };
  moreInfoByRefId: { [key: string]: InboxTaskParent };
  actionableTime: ActionableTime;
  draggedInboxTaskId?: string;
}

function BigScreenKanbanByEisen({
  topLevelInfo,
  inboxTasks,
  optimisticUpdates,
  inboxTasksByRefId,
  moreInfoByRefId,
  actionableTime,
  draggedInboxTaskId,
}: BigScreenKanbanByEisenProps) {
  return (
    <>
      {inboxTasks.length === 0 && <InboxTasksNoTasksCard parent="inbox task" />}
      {inboxTasks.length > 0 && (
        <>
          {EISENS.map((e) => {
            return (
              <Fragment key={e}>
                <StandardDivider
                  title={`${eisenIcon(e)} ${eisenName(e)}`}
                  size="large"
                />
                <KanbanBoard
                  topLevelInfo={topLevelInfo}
                  inboxTasks={inboxTasks}
                  optimisticUpdates={optimisticUpdates}
                  inboxTasksByRefId={inboxTasksByRefId}
                  moreInfoByRefId={moreInfoByRefId}
                  actionableTime={actionableTime}
                  allowEisen={e}
                  draggedInboxTaskId={draggedInboxTaskId}
                />
              </Fragment>
            );
          })}
        </>
      )}
    </>
  );
}

interface BigScreenKanbanProps {
  topLevelInfo: TopLevelInfo;
  inboxTasks: Array<InboxTask>;
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
  inboxTasksByRefId: { [key: string]: InboxTask };
  moreInfoByRefId: { [key: string]: InboxTaskParent };
  actionableTime: ActionableTime;
  allowEisen?: Eisen;
  draggedInboxTaskId?: string;
}

function BigScreenKanban({
  topLevelInfo,
  inboxTasks,
  optimisticUpdates,
  inboxTasksByRefId,
  moreInfoByRefId,
  actionableTime,
  allowEisen,
  draggedInboxTaskId,
}: BigScreenKanbanProps) {
  return (
    <>
      {inboxTasks.length === 0 && <InboxTasksNoTasksCard parent="inbox task" />}
      {inboxTasks.length > 0 && (
        <KanbanBoard
          topLevelInfo={topLevelInfo}
          inboxTasks={inboxTasks}
          optimisticUpdates={optimisticUpdates}
          inboxTasksByRefId={inboxTasksByRefId}
          moreInfoByRefId={moreInfoByRefId}
          actionableTime={actionableTime}
          allowEisen={allowEisen}
          draggedInboxTaskId={draggedInboxTaskId}
        />
      )}
    </>
  );
}

interface ListProps {
  topLevelInfo: TopLevelInfo;
  inboxTasks: Array<InboxTask>;
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
  moreInfoByRefId: { [key: string]: InboxTaskParent };
  onCardMarkDone?: (it: InboxTask) => void;
  onCardMarkNotDone?: (it: InboxTask) => void;
}

function List({
  topLevelInfo,
  inboxTasks,
  moreInfoByRefId,
  optimisticUpdates,
  onCardMarkDone,
  onCardMarkNotDone,
}: ListProps) {
  return (
    <>
      {inboxTasks.length === 0 && <InboxTasksNoTasksCard parent="inbox task" />}
      <InboxTaskStack
        topLevelInfo={topLevelInfo}
        showOptions={{
          showStatus: true,
          showSource: true,
          showEisen: true,
          showDifficulty: true,
          showActionableDate: true,
          showDueDate: true,
          showParent: true,
          showHandleMarkDone: true,
          showHandleMarkNotDone: true,
        }}
        inboxTasks={inboxTasks}
        moreInfoByRefId={moreInfoByRefId}
        optimisticUpdates={optimisticUpdates}
        onCardMarkDone={onCardMarkDone}
        onCardMarkNotDone={onCardMarkNotDone}
      />
    </>
  );
}

function figureOutIfGcIsRecommended(
  entries: Array<InboxTaskFindResultEntry>,
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState },
  inboxTasksToAskForGC: number,
): boolean {
  let finishedTasksCnt = 0;

  for (const entry of entries) {
    if (entry.inbox_task.ref_id in optimisticUpdates) {
      if (
        optimisticUpdates[entry.inbox_task.ref_id].status ===
        InboxTaskStatus.DONE
      ) {
        finishedTasksCnt++;
      } else if (
        optimisticUpdates[entry.inbox_task.ref_id].status ===
        InboxTaskStatus.NOT_DONE
      ) {
        finishedTasksCnt++;
      }
    } else if (entry.inbox_task.status === InboxTaskStatus.DONE) {
      finishedTasksCnt++;
    } else if (entry.inbox_task.status === InboxTaskStatus.NOT_DONE) {
      finishedTasksCnt++;
    }
  }

  return finishedTasksCnt > inboxTasksToAskForGC;
}

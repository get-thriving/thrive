import { z } from "zod";
import {
  Aspect,
  Chapter,
  Contact,
  Goal,
  InboxTask,
  InboxTaskStatus,
  Eisen,
  TodoTaskFindResultEntry,
  DocsHelpSubject,
} from "@jupiter/webapi-client";
import type { DragStart, DropResult } from "@hello-pangea/dnd";
import { DragDropContext } from "@hello-pangea/dnd";
import FlareIcon from "@mui/icons-material/Flare";
import ViewKanbanIcon from "@mui/icons-material/ViewKanban";
import ViewColumnIcon from "@mui/icons-material/ViewColumn";
import ViewListIcon from "@mui/icons-material/ViewList";
import { Grid, Tab, Tabs, Typography } from "@mui/material";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useFetcher } from "react-router";
import { DateTime } from "luxon";
import { Fragment, useContext, useState } from "react";

import { EntityNameComponent } from "#/core/common/component/entity-name";
import { ADateTag } from "#/core/common/component/adate-tag";
import { DifficultyTag } from "#/core/common/component/difficulty-tag";
import { EisenTag } from "#/core/common/component/eisen-tag";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import {
  FilterFewOptionsCompact,
  FilterManyOptions,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { AspectTag } from "#/core/apps/life_plan/sub/aspects/component/tag";
import { eisenIcon, eisenName } from "#/core/common/eisen";
import {
  excludeInboxTasksAlreadyShown,
  filterInboxTasksForDisplay,
  isInboxTaskCoreFieldEditable,
  sortInboxTasksNaturally,
} from "#/core/common/sub/inbox_tasks/root";
import { parentLinkNamespaceFromEntityLinkWire } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import type {
  InboxTaskOptimisticState,
  InboxTaskParent,
} from "#/core/common/sub/inbox_tasks/root";
import { TODO_BOARD_ARCHIVE_WINDOW_DAYS } from "#/core/apps/todo/board-done-groups";
import { TodoBoard } from "#/core/apps/todo/components/board";
import { InboxTaskKanbanBoard } from "#/core/common/sub/inbox_tasks/component/kanban-board";
import {
  SmallScreenKanban,
  SmallScreenKanbanByEisen,
} from "#/core/common/sub/inbox_tasks/component/small-screen-kanban";
import {
  ActionableTime,
  actionableTimeToDateTime,
} from "#/core/infra/actionable-time";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import type { SomeErrorNoData } from "#/core/infra/action-result";
import { ChapterTag } from "#/core/apps/life_plan/sub/chapters/components/tag";
import { GoalTag } from "#/core/apps/life_plan/sub/goals/components/tag";
import { ContactTag } from "#/core/common/sub/contacts/component/contact-tag";
import { LocationTag } from "#/core/common/sub/locations/component/location-tag";
import { aDateToDate } from "#/core/common/adate";
import { TabPanel } from "#/core/infra/component/tab-panel";
import { InboxTaskStatusTag } from "#/core/common/sub/inbox_tasks/component/status-tag";
import { InboxTaskStack } from "#/core/common/sub/inbox_tasks/component/stack";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  // The board's done column also shows what was finished in the last seven
  // days, archived or not. There can be tens of thousands of archived todos, so
  // that is asked for on its own, with the finished-date cut made by the API.
  // The user's timezone is not known here, so ask for a day more than seven and
  // let the board make the exact cut, which is what needs the timezone.
  const finishedSince = DateTime.now()
    .toUTC()
    .minus({ days: TODO_BOARD_ARCHIVE_WINDOW_DAYS + 1 })
    .toISO();

  const [response, recentlyFinishedResponse, allContacts] = await Promise.all([
    apiClient.todo.todoTaskFind({
      allow_archived: false,
      include_notes: false,
      include_life_plan: true,
      include_contacts: true,
      include_locations: true,
      include_inbox_tasks: true,
    }),
    apiClient.todo.todoTaskFind({
      allow_archived: true,
      filter_finished_after: finishedSince,
      include_notes: false,
      include_life_plan: false,
      include_contacts: true,
      include_locations: true,
      include_inbox_tasks: true,
    }),
    apiClient.contacts.contactFind({
      allow_archived: false,
    }),
  ]);

  return {
    entries: response.entries,
    // The ones that are not archived are in `entries` already.
    archivedEntries: recentlyFinishedResponse.entries.filter(
      (entry) => entry.todo_task.archived,
    ),
    allContacts: allContacts.contacts as Array<Contact>,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

enum View {
  SWIFTVIEW = "swiftview",
  LIST = "list",
  KANBAN_BY_EISEN = "kanban-by-eisen",
  KANBAN = "kanban",
  BOARD = "board",
}

const EISENS = [
  Eisen.IMPORTANT_AND_URGENT,
  Eisen.URGENT,
  Eisen.IMPORTANT,
  Eisen.REGULAR,
];

const PANEL_ID = "todos";

const FILTERS = z.object({
  contacts: z.array(z.string()).default([]),
  view: z.nativeEnum(View).default(View.SWIFTVIEW),
  actionableTime: z.nativeEnum(ActionableTime).default(ActionableTime.NOW),
});

export default function Todos() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();
  const kanbanBoardMoveFetcher = useFetcher<SomeErrorNoData>();

  const [
    {
      contacts: selectedContactsRefId,
      view: selectedView,
      actionableTime: selectedActionableTime,
    },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);
  const [optimisticUpdates, setOptimisticUpdates] = useState<{
    [key: string]: InboxTaskOptimisticState;
  }>({});
  const [draggedInboxTaskId, setDraggedInboxTaskId] = useState<
    string | undefined
  >(undefined);

  const entries = loaderData.entries as Array<TodoTaskFindResultEntry>;

  function matchesSelectedContacts(entry: TodoTaskFindResultEntry): boolean {
    return (
      selectedContactsRefId.length === 0 ||
      entry.contacts?.some((contact: Contact) =>
        selectedContactsRefId.includes(contact.ref_id),
      )
    );
  }

  const filteredEntries = entries.filter(matchesSelectedContacts);
  const filteredArchivedEntries = (
    loaderData.archivedEntries as Array<TodoTaskFindResultEntry>
  ).filter(matchesSelectedContacts);

  const sortedEntries = [...filteredEntries].sort((a, b) =>
    a.todo_task.name.localeCompare(b.todo_task.name),
  );

  const todoInboxEntries = filteredEntries.filter(
    (entry) => entry.inbox_task !== undefined && entry.inbox_task !== null,
  );
  const sortedTodoInboxTasks = sortInboxTasksNaturally(
    todoInboxEntries.map((entry) => entry.inbox_task as InboxTask),
  );

  const inboxTasksByRefId: { [key: string]: InboxTask } = {};
  const moreInfoByRefId: { [key: string]: InboxTaskParent } = {};
  for (const entry of todoInboxEntries) {
    const inboxTask = entry.inbox_task as InboxTask;
    inboxTasksByRefId[inboxTask.ref_id] = inboxTask;
    moreInfoByRefId[inboxTask.ref_id] = parentOf(entry);
  }

  const archivedInboxTasks = filteredArchivedEntries.map(
    (entry) => entry.inbox_task as InboxTask,
  );
  const boardMoreInfoByRefId: { [key: string]: InboxTaskParent } = {
    ...moreInfoByRefId,
  };
  for (const entry of filteredArchivedEntries) {
    boardMoreInfoByRefId[(entry.inbox_task as InboxTask).ref_id] =
      parentOf(entry);
  }

  function showMoved(refId: string, status: InboxTaskStatus, eisen?: Eisen) {
    setOptimisticUpdates((oldOptimisticUpdates) => ({
      ...oldOptimisticUpdates,
      [refId]: { status, eisen },
    }));
  }

  function postMove(fields: Record<string, string>) {
    kanbanBoardMoveFetcher.submit(fields, {
      method: "post",
      action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
    });
  }

  function handleBoardMove(it: InboxTask, status: InboxTaskStatus) {
    showMoved(
      it.ref_id,
      status,
      optimisticUpdates[it.ref_id]?.eisen ?? it.eisen,
    );
    postMove({ id: it.ref_id, status });
  }

  function onDragStart(start: DragStart) {
    setDraggedInboxTaskId(start.draggableId);
  }

  function onDragEnd(result: DropResult) {
    setDraggedInboxTaskId(undefined);

    if (!result.destination) {
      return;
    }

    const destination = result.destination.droppableId.split(":");
    const droppableEisen = destination[1];
    const status = destination[2] as InboxTaskStatus;
    const eisen =
      droppableEisen === "undefined" ? undefined : (droppableEisen as Eisen);

    const inboxTask = inboxTasksByRefId[result.draggableId];
    // The Eisenhower box of a task whose core fields its source keeps (a
    // habit's, a chore's) does not change: it moves between columns only.
    const coreEditable = isInboxTaskCoreFieldEditable(
      parentLinkNamespaceFromEntityLinkWire(inboxTask.owner),
    );
    if (!coreEditable && eisen && inboxTask.eisen !== eisen) {
      return;
    }

    showMoved(result.draggableId, status, eisen);
    postMove({
      id: result.draggableId,
      eisen: (coreEditable && eisen?.toString()) || "no-go",
      status,
    });
  }

  function markCard(it: InboxTask, status: InboxTaskStatus) {
    showMoved(
      it.ref_id,
      status,
      optimisticUpdates[it.ref_id]?.eisen ?? it.eisen,
    );
    // After the card has shown its new state.
    setTimeout(() => postMove({ id: it.ref_id, status }), 0);
  }

  const handleCardMarkDone = (it: InboxTask) =>
    markCard(it, InboxTaskStatus.DONE);
  const handleCardMarkNotDone = (it: InboxTask) =>
    markCard(it, InboxTaskStatus.NOT_DONE);

  return (
    <EntityPanel
      kind="trunk"
      key={"todos"}
      count={sortedEntries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="todos-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/todos/new",
            }),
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
                  value: View.LIST,
                  text: "List",
                  icon: <ViewListIcon />,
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
                {
                  value: View.BOARD,
                  text: "Board",
                  icon: <ViewColumnIcon />,
                },
              ],
              (view) => setFilters({ view }),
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
              (actionableTime) => setFilters({ actionableTime }),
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
        <GlobalError actionResult={kanbanBoardMoveFetcher.data} />
        <FieldError
          actionResult={kanbanBoardMoveFetcher.data}
          fieldName="/status"
        />
        <FieldError
          actionResult={kanbanBoardMoveFetcher.data}
          fieldName="/eisen"
        />

        {/* Display a single "no entries" card at the very top, depending on selectedView */}
        {sortedEntries.length === 0 && (
          <EntityNoNothingCard
            helpSubject={DocsHelpSubject.TODOS}
            title="You Have To Start Somewhere"
            message="There are no todo tasks to show. You can create a new task."
            newEntityLocations="/app/workspace/apps/todos/new"
          />
        )}

        {/* Main view rendering */}
        {selectedView === View.LIST && sortedEntries.length > 0 && (
          <EntityStack>
            {sortedEntries.map((entry) => {
              const todoTask = entry.todo_task;
              const inboxTask = entry.inbox_task ?? undefined;
              return (
                <EntityCard
                  entityId={`todo-task-${todoTask.ref_id}`}
                  key={`todo-task-${todoTask.ref_id}`}
                  {...(inboxTask && {
                    allowMarkDone: true,
                    allowMarkNotDone: true,
                    onMarkDone: () => handleCardMarkDone(inboxTask),
                    onMarkNotDone: () => handleCardMarkNotDone(inboxTask),
                  })}
                >
                  <UserLightChip
                    user={entry.owner}
                    currentUserRefId={topLevelInfo.user.ref_id}
                  />
                  <EntityLink
                    to={`/app/workspace/apps/todos/${todoTask.ref_id}`}
                  >
                    <EntityNameComponent name={todoTask.name} />
                    {entry.aspect && (
                      <AspectTag aspect={entry.aspect as Aspect} />
                    )}
                    {entry.chapter && (
                      <ChapterTag chapter={entry.chapter as Chapter} />
                    )}
                    {entry.goal && <GoalTag goal={entry.goal as Goal} />}
                    {entry.contacts?.map((contact) => (
                      <ContactTag key={contact.ref_id} contact={contact} />
                    ))}
                    {entry.location && (
                      <LocationTag location={entry.location} />
                    )}
                    {inboxTask && (
                      <InboxTaskStatusTag
                        status={
                          optimisticUpdates[inboxTask.ref_id]?.status ??
                          inboxTask.status
                        }
                      />
                    )}
                    {inboxTask && (
                      <EisenTag
                        eisen={
                          optimisticUpdates[inboxTask.ref_id]?.eisen ??
                          inboxTask.eisen
                        }
                      />
                    )}
                    {inboxTask && (
                      <DifficultyTag difficulty={inboxTask.difficulty} />
                    )}
                    {inboxTask?.actionable_date && (
                      <ADateTag
                        label="Actionable from"
                        date={inboxTask.actionable_date}
                      />
                    )}
                    {inboxTask?.due_date && (
                      <ADateTag label="Due at" date={inboxTask.due_date} />
                    )}
                  </EntityLink>
                </EntityCard>
              );
            })}
          </EntityStack>
        )}

        {/* Kanban/Swift/Eisen views */}
        {selectedView === View.SWIFTVIEW && sortedTodoInboxTasks.length > 0 && (
          <>
            <TodoSwiftView
              topLevelInfo={topLevelInfo}
              isBigScreen={isBigScreen}
              inboxTasks={sortedTodoInboxTasks}
              optimisticUpdates={optimisticUpdates}
              moreInfoByRefId={moreInfoByRefId}
              actionableTime={selectedActionableTime}
              onCardMarkDone={handleCardMarkDone}
              onCardMarkNotDone={handleCardMarkNotDone}
            />
          </>
        )}

        {selectedView === View.BOARD &&
          (sortedTodoInboxTasks.length > 0 ||
            archivedInboxTasks.length > 0) && (
            <TodoBoard
              topLevelInfo={topLevelInfo}
              inboxTasks={sortedTodoInboxTasks}
              archivedInboxTasks={archivedInboxTasks}
              moreInfoByRefId={boardMoreInfoByRefId}
              optimisticUpdates={optimisticUpdates}
              actionableTime={selectedActionableTime}
              onMove={handleBoardMove}
            />
          )}

        {selectedView === View.KANBAN &&
          sortedTodoInboxTasks.length > 0 &&
          isBigScreen && (
            <>
              <DragDropContext onDragStart={onDragStart} onDragEnd={onDragEnd}>
                <InboxTaskKanbanBoard
                  topLevelInfo={topLevelInfo}
                  inboxTasks={sortedTodoInboxTasks}
                  optimisticUpdates={optimisticUpdates}
                  inboxTasksByRefId={inboxTasksByRefId}
                  moreInfoByRefId={moreInfoByRefId}
                  actionableTime={selectedActionableTime}
                  draggedInboxTaskId={draggedInboxTaskId}
                  showOptions={{
                    showSource: false,
                    showEisen: true,
                    showDifficulty: true,
                    showDueDate: true,
                  }}
                  cardLinkResolver={todoCardLink}
                />
              </DragDropContext>
            </>
          )}

        {selectedView === View.KANBAN_BY_EISEN &&
          sortedTodoInboxTasks.length > 0 &&
          isBigScreen && (
            <>
              <DragDropContext onDragStart={onDragStart} onDragEnd={onDragEnd}>
                {EISENS.map((e) => (
                  <Fragment key={e}>
                    <StandardDivider
                      title={`${eisenIcon(e)} ${eisenName(e)}`}
                      size="large"
                    />
                    <InboxTaskKanbanBoard
                      topLevelInfo={topLevelInfo}
                      inboxTasks={sortedTodoInboxTasks}
                      optimisticUpdates={optimisticUpdates}
                      inboxTasksByRefId={inboxTasksByRefId}
                      moreInfoByRefId={moreInfoByRefId}
                      actionableTime={selectedActionableTime}
                      allowEisen={e}
                      draggedInboxTaskId={draggedInboxTaskId}
                      showOptions={{
                        showSource: false,
                        showEisen: false,
                        showDifficulty: true,
                        showDueDate: true,
                      }}
                      cardLinkResolver={todoCardLink}
                    />
                  </Fragment>
                ))}
              </DragDropContext>
            </>
          )}

        {selectedView === View.KANBAN &&
          sortedTodoInboxTasks.length > 0 &&
          !isBigScreen && (
            <>
              <SmallScreenKanban
                topLevelInfo={topLevelInfo}
                inboxTasks={sortedTodoInboxTasks}
                optimisticUpdates={optimisticUpdates}
                moreInfoByRefId={moreInfoByRefId}
                actionableTime={selectedActionableTime}
                onCardMarkDone={handleCardMarkDone}
                onCardMarkNotDone={handleCardMarkNotDone}
                emptyParent="todo task"
                emptyParentLabel="New Todo Task"
                emptyParentNewLocations="/app/workspace/apps/todos/new"
                cardLinkResolver={todoCardLink}
              />
            </>
          )}

        {selectedView === View.KANBAN_BY_EISEN &&
          sortedTodoInboxTasks.length > 0 &&
          !isBigScreen && (
            <>
              <SmallScreenKanbanByEisen
                topLevelInfo={topLevelInfo}
                inboxTasks={sortedTodoInboxTasks}
                optimisticUpdates={optimisticUpdates}
                moreInfoByRefId={moreInfoByRefId}
                actionableTime={selectedActionableTime}
                onCardMarkDone={handleCardMarkDone}
                onCardMarkNotDone={handleCardMarkNotDone}
                emptyParent="todo task"
                emptyParentLabel="New Todo Task"
                emptyParentNewLocations="/app/workspace/apps/todos/new"
                cardLinkResolver={todoCardLink}
              />
            </>
          )}
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

interface TodoSwiftViewProps {
  topLevelInfo: TopLevelInfo;
  isBigScreen: boolean;
  inboxTasks: Array<InboxTask>;
  optimisticUpdates: { [key: string]: InboxTaskOptimisticState };
  moreInfoByRefId: { [key: string]: InboxTaskParent };
  actionableTime: ActionableTime;
  onCardMarkDone: (inboxTask: InboxTask) => void;
  onCardMarkNotDone: (inboxTask: InboxTask) => void;
}

function TodoSwiftView(props: TodoSwiftViewProps) {
  const endOfToday = aDateToDate(props.topLevelInfo.today).endOf("day");
  const endOfWeek = aDateToDate(props.topLevelInfo.today)
    .endOf("week")
    .endOf("day");
  const endOfMonth = aDateToDate(props.topLevelInfo.today)
    .endOf("month")
    .endOf("day");
  const startOfTomorrow = endOfToday.plus({ days: 1 }).startOf("day");
  const startAfterWeek = endOfWeek.plus({ days: 1 }).startOf("day");
  const startAfterMonth = endOfMonth.plus({ days: 1 }).startOf("day");
  const actionableDate = actionableTimeToDateTime(
    props.actionableTime,
    props.topLevelInfo.user.timezone,
  );

  // Open tasks actionable by the date picked and due between the two dates.
  function due(options: {
    start?: DateTime;
    end?: DateTime;
    includeIfNoDueDate?: boolean;
  }) {
    return filterInboxTasksForDisplay(
      props.inboxTasks,
      props.moreInfoByRefId,
      props.optimisticUpdates,
      {
        allowArchived: false,
        allowStatuses: [
          InboxTaskStatus.NOT_STARTED,
          InboxTaskStatus.IN_PROGRESS,
          InboxTaskStatus.BLOCKED,
        ],
        includeIfNoActionableDate: true,
        actionableDateEnd: actionableDate,
        includeIfNoDueDate: options.includeIfNoDueDate,
        dueDateStart: options.start,
        dueDateEnd: options.end,
      },
    );
  }

  const dueToday = due({ end: endOfToday });
  const dueThisWeek = excludeInboxTasksAlreadyShown(
    due({ start: startOfTomorrow, end: endOfWeek }),
    dueToday,
  );
  const dueThisMonth = excludeInboxTasksAlreadyShown(
    due({ start: startAfterWeek, end: endOfMonth }),
    [...dueToday, ...dueThisWeek],
  );
  const dueLater = excludeInboxTasksAlreadyShown(
    due({ start: startAfterMonth, includeIfNoDueDate: true }),
    [...dueToday, ...dueThisWeek, ...dueThisMonth],
  );

  const buckets: Array<{
    label: string;
    tasks: Array<InboxTask>;
    initialDueDate: "day" | "week" | "month" | "year";
  }> = [
    { label: "Due today", tasks: dueToday, initialDueDate: "day" },
    { label: "Due this week", tasks: dueThisWeek, initialDueDate: "week" },
    { label: "Due this month", tasks: dueThisMonth, initialDueDate: "month" },
    { label: "Due later", tasks: dueLater, initialDueDate: "year" },
  ];

  // A phone opens on the first bucket with something in it.
  const [selectedTab, setSelectedTab] = useState(
    Math.max(
      0,
      buckets.findIndex((bucket) => bucket.tasks.length > 0),
    ),
  );

  const sharedProps = {
    topLevelInfo: props.topLevelInfo,
    showOptions: {
      showStatus: true,
      showSource: false,
      showEisen: true,
      showDifficulty: true,
      showDueDate: true,
      showParent: true,
      showHandleMarkDone: true,
      showHandleMarkNotDone: true,
    },
    optimisticUpdates: props.optimisticUpdates,
    moreInfoByRefId: props.moreInfoByRefId,
    onCardMarkDone: props.onCardMarkDone,
    onCardMarkNotDone: props.onCardMarkNotDone,
    cardLinkResolver: todoCardLink,
  };

  function renderBucket(
    bucket: (typeof buckets)[number],
    showHeading: boolean,
  ) {
    return (
      <>
        {showHeading && (
          <Typography variant="h6" sx={{ mb: 1 }}>
            {bucket.label}
          </Typography>
        )}
        {bucket.tasks.length > 0 ? (
          <InboxTaskStack {...sharedProps} inboxTasks={bucket.tasks} />
        ) : (
          <EntityNoNothingCard
            helpSubject={DocsHelpSubject.TODOS}
            title="Nothing In This Bucket"
            message="No todo tasks match this due-date bucket and actionable filter."
            newEntityLocations={`/app/workspace/apps/todos/new?initialDueDate=${bucket.initialDueDate}`}
          />
        )}
      </>
    );
  }

  if (props.isBigScreen) {
    return (
      <Grid container spacing={2}>
        {buckets.map((bucket) => (
          <Grid key={bucket.label} size={{ xs: 12, md: 3 }}>
            {renderBucket(bucket, true)}
          </Grid>
        ))}
      </Grid>
    );
  }

  return (
    <>
      <Tabs
        value={selectedTab}
        variant="fullWidth"
        onChange={(_, newValue) => setSelectedTab(newValue)}
      >
        {buckets.map((bucket) => (
          <Tab key={bucket.label} label={bucket.label} />
        ))}
      </Tabs>
      {buckets.map((bucket, index) => (
        <TabPanel key={bucket.label} value={selectedTab} index={index}>
          {renderBucket(bucket, false)}
        </TabPanel>
      ))}
    </>
  );
}

/** Where a card of a todo's task leads: to the todo. */
function todoCardLink(inboxTask: InboxTask, parent?: InboxTaskParent): string {
  return parent?.todoTask
    ? `/app/workspace/apps/todos/${parent.todoTask.ref_id}`
    : `/app/workspace/core/inbox-tasks/${inboxTask.ref_id}`;
}

/** What a card of a todo's task shows of the todo. */
function parentOf(entry: TodoTaskFindResultEntry): InboxTaskParent {
  return {
    todoTask: entry.todo_task,
    owner: entry.owner,
    accessStatus: entry.access_status,
    location: entry.location ?? undefined,
  };
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the todo tasks! Please try again!`,
});

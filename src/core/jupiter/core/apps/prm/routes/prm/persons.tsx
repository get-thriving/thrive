import { z } from "zod";
import GroupWorkIcon from "@mui/icons-material/GroupWork";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useFetcher } from "react-router";
import { useContext, useState } from "react";
import {
  DocsHelpSubject,
  InboxTask,
  InboxTaskStatus,
  WidgetDimension,
} from "@jupiter/webapi-client";
import type {
  Circle,
  PersonFindResultEntry,
  Tag,
} from "@jupiter/webapi-client";
import { Box, Tab, Tabs } from "@mui/material";
import { DateTime } from "luxon";

import {
  PERSON_CATCH_UP,
  PERSON_OCCASION,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { DifficultyTag } from "#/core/common/component/difficulty-tag";
import { EisenTag } from "#/core/common/component/eisen-tag";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { SyncChip } from "#/core/common/component/sync-chip";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "#/core/infra/component/error-boundary";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { PeriodTag } from "#/core/common/component/period-tag";
import { CircleTag } from "#/core/apps/prm/sub/circle/components/tag";
import { UserLightChip } from "#/core/users/components/user-light-chip";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import {
  NavMultipleSpread,
  NavSingle,
  FilterManyOptions,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { LocationTag } from "#/core/common/sub/locations/component/location-tag";
import {
  inboxTaskFindEntryToParent,
  InboxTaskOptimisticState,
  sortInboxTasksNaturally,
} from "#/core/common/sub/inbox_tasks/root";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { WidgetContainer } from "#/core/home/component/common";
import { UpcomingBirthdaysWidget } from "#/core/apps/prm/sub/person/component/upcoming-birthdays-widget";
import { UpcomingCatchUpsWidget } from "#/core/apps/prm/sub/person/component/upcoming-catch-ups-widget";
import { TabPanel } from "#/core/infra/component/tab-panel";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { useSectionFilters } from "#/core/infra/component/use-section-filter";
import { passesFilter } from "#/core/infra/section-filters";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataTrunkLabel } from "#/core/infra/strata/strata-trunk-label";

export const handle = {
  displayType: DisplayType.TRUNK,
  strata: { size: "B", grow: true } satisfies StrataHandle,
  label: strataTrunkLabel,
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  const [body, circlesResult, allTags, personInboxTasksResponse] =
    await Promise.all([
      apiClient.prm.personFind({
        allow_archived: false,
        include_occasions: false,
        include_circle_ref_ids: true,
        include_catch_up_inbox_tasks: false,
        include_occasion_inbox_tasks: false,
        include_occasion_time_event_blocks: false,
        include_notes: false,
        include_tags: true,
      }),
      apiClient.prm.circleFind({
        allow_archived: false,
        filter_ref_ids: null,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.inboxTasks.inboxTaskFind({
        allow_archived: false,
        filter_namespace: [PERSON_OCCASION, PERSON_CATCH_UP],
      }),
    ]);

  return {
    entries: body.entries,
    allCircles: circlesResult.circles,
    allTags: allTags.tags,
    personInboxTasks: personInboxTasksResponse.entries,
  };
}

// The list is the whole of the trunk, and a person's column opens beside it, so
// stepping from one person to another would otherwise reload every person
// (hundreds) just to show the same list. A plain move between views leaves it
// alone; anything that submits something reloads it as usual.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  if (
    args.formMethod === undefined &&
    args.currentUrl.pathname !== args.nextUrl.pathname
  ) {
    return false;
  }
  return standardShouldRevalidate(args);
};

const PANEL_ID = "persons";

const WIDGET_GEOMETRY = {
  row: 0,
  col: 0,
  dimension: WidgetDimension.DIM_KX1,
};

const FILTERS = z.object({
  circles: z.array(z.string()).default([]),
  tags: z.array(z.string()).default([]),
});

export default function Persons() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();

  const entries = loaderData.entries as Array<PersonFindResultEntry>;

  const [
    { circles: selectedCirclesRefId, tags: selectedTagsRefId },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);
  const [optimisticUpdates, setOptimisticUpdates] = useState<{
    [key: string]: InboxTaskOptimisticState;
  }>({});

  const circlesByRefId = new Map(
    loaderData.allCircles.map((c) => [c.ref_id, c]),
  );

  const filteredEntries = entries.filter(
    (entry) =>
      passesFilter(selectedCirclesRefId, entry.circle_ref_ids) &&
      passesFilter(selectedTagsRefId, entry.tags),
  );

  const personEntriesByRefId: {
    [key: string]: ReturnType<typeof inboxTaskFindEntryToParent>;
  } = Object.fromEntries(
    loaderData.personInboxTasks.map((entry) => [
      entry.inbox_task.ref_id,
      inboxTaskFindEntryToParent(entry),
    ]),
  );

  const cardActionFetcher = useFetcher();

  function markCard(it: InboxTask, status: InboxTaskStatus) {
    setOptimisticUpdates((prev) => ({
      ...prev,
      [it.ref_id]: { status, eisen: prev[it.ref_id]?.eisen ?? it.eisen },
    }));
    // After the card has shown its new state.
    setTimeout(() => {
      cardActionFetcher.submit(
        { id: it.ref_id, status },
        {
          method: "post",
          action: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
        },
      );
    }, 0);
  }

  const rightNow = DateTime.local({ zone: topLevelInfo.user.timezone });

  const personTasks = {
    personInboxTasks: sortInboxTasksNaturally(
      loaderData.personInboxTasks.map((e) => e.inbox_task),
    ),
    personEntriesByRefId,
    optimisticUpdates,
    onCardMarkDone: (it: InboxTask) => markCard(it, InboxTaskStatus.DONE),
    onCardMarkNotDone: (it: InboxTask) =>
      markCard(it, InboxTaskStatus.NOT_DONE),
  };

  const [smallScreenTab, setSmallScreenTab] = useState(0);

  const persons = (
    <>
      {filteredEntries.length === 0 && (
        <EntityNoNothingCard
          title="You Have To Start Somewhere"
          message="There are no persons to show with the current filters. You can create a new person."
          newEntityLocations="/app/workspace/apps/prm/persons/new"
          helpSubject={DocsHelpSubject.PRM}
        />
      )}
      <EntityStack>
        {filteredEntries.map((entry) => (
          <PersonCard
            key={entry.person.ref_id}
            entry={entry}
            circlesByRefId={circlesByRefId}
            topLevelInfo={topLevelInfo}
          />
        ))}
      </EntityStack>
    </>
  );

  const widgetProps = {
    rightNow,
    timezone: topLevelInfo.user.timezone,
    topLevelInfo,
    personTasks,
    geometry: WIDGET_GEOMETRY,
  };
  const birthdays = <UpcomingBirthdaysWidget {...widgetProps} />;
  const catchUps = <UpcomingCatchUpsWidget {...widgetProps} />;

  return (
    <EntityPanel
      kind="trunk"
      key={"persons"}
      count={filteredEntries.length}
      returnLocation="/app/workspace"
      actions={
        <SectionActions
          id="persons-actions"
          topLevelInfo={topLevelInfo}
          inputsEnabled={true}
          actions={[
            NavSingle({
              id: "trunk-new-leaf-entity",
              text: "New",
              link: "/app/workspace/apps/prm/persons/new",
            }),
            NavMultipleSpread({
              navs: [
                NavSingle({
                  text: "Circles",
                  link: `/app/workspace/apps/prm/circles`,
                  icon: <GroupWorkIcon />,
                }),
              ],
            }),
            FilterManyOptions(
              "Circles",
              loaderData.allCircles.map((c) => ({
                value: c.ref_id,
                text: String(c.name),
              })),
              selectedCirclesRefId,
              (circles) => setFilters({ circles }),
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
          ]}
        />
      }
    >
      <NestingAwareBlock>
        {/* Big screen: the persons, with the widgets beside them */}
        {isBigScreen && (
          <Box sx={{ display: "flex", alignItems: "flex-start", gap: 2 }}>
            <Box sx={{ flex: 1, minWidth: 0 }}>{persons}</Box>
            <Box
              sx={{
                width: "320px",
                flexShrink: 0,
                display: "flex",
                flexDirection: "column",
                gap: 2,
              }}
            >
              <WidgetContainer geometry={WIDGET_GEOMETRY}>
                {birthdays}
              </WidgetContainer>
              <WidgetContainer geometry={WIDGET_GEOMETRY}>
                {catchUps}
              </WidgetContainer>
            </Box>
          </Box>
        )}

        {/* Small screen: the persons and the widgets on tabs */}
        {!isBigScreen && (
          <>
            <Tabs
              value={smallScreenTab}
              variant="fullWidth"
              onChange={(_, newValue) => setSmallScreenTab(newValue)}
            >
              <Tab label="People" />
              <Tab label="Tasks" />
            </Tabs>

            <TabPanel value={smallScreenTab} index={0}>
              {persons}
            </TabPanel>

            <TabPanel value={smallScreenTab} index={1}>
              <Box sx={{ display: "flex", flexDirection: "column", gap: 2 }}>
                {birthdays}
                {catchUps}
              </Box>
            </TabPanel>
          </>
        )}
      </NestingAwareBlock>
      <NestedOutlet />
    </EntityPanel>
  );
}

interface PersonCardProps {
  entry: PersonFindResultEntry;
  circlesByRefId: Map<string, Circle>;
  topLevelInfo: TopLevelInfo;
}

function PersonCard({ entry, circlesByRefId, topLevelInfo }: PersonCardProps) {
  return (
    <EntityCard entityId={`person-${entry.person.ref_id}`}>
      <UserLightChip
        user={entry.owner}
        currentUserRefId={topLevelInfo.user.ref_id}
      />
      <EntityLink to={`/app/workspace/apps/prm/persons/${entry.person.ref_id}`}>
        <EntityNameComponent name={entry.contact.name} />
        <SyncChip kind="person" entity={entry.person} />
        {entry.circle_ref_ids
          .map((circleRefId) => circlesByRefId.get(circleRefId))
          .filter((c): c is NonNullable<typeof c> => Boolean(c))
          .map((circle) => (
            <CircleTag key={`circle-${circle.ref_id}`} circle={circle} />
          ))}
        {entry.person.catch_up_params && (
          <>
            <PeriodTag period={entry.person.catch_up_params.period} />
            {entry.person.catch_up_params.eisen && (
              <EisenTag eisen={entry.person.catch_up_params.eisen} />
            )}
            {entry.person.catch_up_params.difficulty && (
              <DifficultyTag
                difficulty={entry.person.catch_up_params.difficulty}
              />
            )}
          </>
        )}
        {entry.tags?.map((tag: Tag) => (
          <TagTag key={tag.ref_id} tag={tag} />
        ))}
        {entry.location && <LocationTag location={entry.location} />}
      </EntityLink>
    </EntityCard>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading the PRM! Please try again!`,
});

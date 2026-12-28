import type {
  Circle,
  Contact,
  EntityId,
  Location,
  Person,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import {
  FormControl,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
} from "@mui/material";
import { useMemo } from "react";

import { CircleMultiSelect } from "#/core/apps/prm/sub/circle/components/multi-select";
import type { PersonCatchUpValue } from "#/core/apps/prm/sub/person/inline-rows";
import {
  personNameProblem,
  personRowFields,
  personRowValues,
} from "#/core/apps/prm/sub/person/inline-rows";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { RecurringTaskWindowSelect } from "#/core/common/component/recurring-task-window-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { entityLinkStd } from "#/core/common/entity-link";
import { periodName } from "#/core/common/recurring-task-period";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

// How long typing, or picking circles, must stop for before it is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface PersonInlineEditorProps {
  /** The person's page, whose action takes the rows. */
  action: string;
  topLevelInfo: TopLevelInfo;
  person: Person;
  contact: Contact;
  tags: Array<Tag>;
  allTags: Array<Tag>;
  location?: Location | null;
  allCircles: Array<Circle>;
  personCircles: Array<Circle>;
  circleRefIds: Array<EntityId>;
  maxCirclesPerPerson: number;
  inputsEnabled: boolean;
  entityOwner?: UserLight;
}

/** The viewer's circles, and the person's ones that are not the viewer's. */
function mergeForeignCircles(
  viewerCircles: Array<Circle>,
  personCircles: Array<Circle>,
): Array<Circle> {
  const byRefId = new Map(viewerCircles.map((c) => [c.ref_id, c]));
  for (const circle of personCircles) {
    if (!byRefId.has(circle.ref_id)) {
      byRefId.set(circle.ref_id, circle);
    }
  }
  return Array.from(byRefId.values());
}

/**
 * A person's properties, edited in place (ADR 0029). Each row saves on its
 * own when it changes, and says whether it is saved; there is no Save. A
 * change only changes the person: its tasks, and its occasions', follow it
 * when it is synced.
 */
export function PersonInlineEditor(props: PersonInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = personRowValues(
    props.person,
    props.contact,
    props.circleRefIds,
  );
  const enabled = props.inputsEnabled;

  // Shared persons may reference circles from another workspace. Include
  // those for display, but keep the associations read-only.
  const circlesInWorkspace = props.circleRefIds.every((refId) =>
    props.allCircles.some((circle) => circle.ref_id === refId),
  );
  const allCircles = useMemo(
    () => mergeForeignCircles(props.allCircles, props.personCircles),
    [props.allCircles, props.personCircles],
  );

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: personRowFields.name,
    validate: personNameProblem,
  });
  const circles = useInlineRow({
    action: props.action,
    row: "circles",
    saved: saved.circles,
    toFields: personRowFields.circles,
  });
  const catchUp = useInlineRow({
    action: props.action,
    row: "catch-up",
    saved: saved.catchUp,
    toFields: personRowFields.catchUp,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: personRowFields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: personRowFields.difficulty,
  });
  const taskWindow = useInlineRow({
    action: props.action,
    row: "window",
    saved: saved.window,
    toFields: personRowFields.window,
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: personRowFields.calendar,
  });

  const period = catchUp.value;
  const caughtUp = period !== "none";
  const summary = caughtUp ? periodName(period) : "No catch up";

  return (
    <StrataSection
      id="person-properties-section"
      fixed
      title="Properties"
      // Plain text, like the period: the buttons are in the Sync section.
      summary={
        props.person.sync_pending_since ? `${summary} · not synced` : summary
      }
    >
      <Stack spacing={1.5} useFlexGap>
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
          <InlineRowField id="name" label="Name" row={name}>
            <OutlinedInput
              id="name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
              disabled={!enabled}
              value={name.value}
              onChange={(e) => name.edit(e.target.value)}
              onBlur={() => name.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  name.commit();
                }
              }}
            />
          </InlineRowField>

          <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
            <TagsEditor
              name="tags"
              label={null}
              aloneOnLine={!isBigScreen}
              allTags={props.allTags}
              linkedTags={props.tags}
              defaultValue={props.tags.map((tag) => tag.ref_id)}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner?.ref_id}
              owner={entityLinkStd(NamedEntityTag.PERSON, props.person.ref_id)}
            />
          </FormControl>

          <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
            <LocationsEditor
              name="locations"
              aloneOnLine
              linkedLocation={props.location}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner?.ref_id}
              owner={entityLinkStd(NamedEntityTag.PERSON, props.person.ref_id)}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="circles" label="Circles" row={circles}>
          <CircleMultiSelect
            name="circleRefIds"
            label="Circles"
            inputsEnabled={enabled && circlesInWorkspace}
            disabled={!circlesInWorkspace}
            allCircles={allCircles}
            value={circles.value}
            maxSelections={props.maxCirclesPerPerson}
            onChange={(value) => circles.commit(value, TYPING_SAVE_AFTER_MS)}
          />
        </InlineRowField>

        <StandardDivider title="Catch Up" size="large" />

        <InlineRowField id="catch-up" label="Period" row={catchUp}>
          <ToggleButtonGroup
            value={period}
            exclusive
            fullWidth
            size="small"
            aria-label="Period"
            onChange={(_, value: PersonCatchUpValue | null) => {
              if (value !== null) {
                catchUp.commit(value);
              }
            }}
          >
            <ToggleButton value="none" disabled={!enabled}>
              None
            </ToggleButton>
            {Object.values(RecurringTaskPeriod).map((p) => (
              <ToggleButton key={p} value={p} disabled={!enabled}>
                {periodName(p, isBigScreen)}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
        </InlineRowField>

        {caughtUp && (
          <>
            <InlineRowField id="eisen" label="Eisenhower" row={eisen}>
              <EisenhowerSelect
                name="catchUpEisen"
                defaultValue={eisen.value}
                inputsEnabled={enabled}
                onChange={(value) => eisen.commit(value)}
              />
            </InlineRowField>

            <InlineRowField id="difficulty" label="Difficulty" row={difficulty}>
              <DifficultySelect
                name="catchUpDifficulty"
                defaultValue={difficulty.value}
                inputsEnabled={enabled}
                onChange={(value) => difficulty.commit(value)}
              />
            </InlineRowField>

            {period !== RecurringTaskPeriod.DAILY && (
              <InlineRowField id="window" label="Window" row={taskWindow}>
                <RecurringTaskWindowSelect
                  id="person-window"
                  period={period}
                  value={taskWindow.value}
                  inputsEnabled={enabled}
                  onChange={(value) => taskWindow.commit(value)}
                />
              </InlineRowField>
            )}

            {/* Only catch ups are scheduled, and only with the calendar. */}
            {isWorkspaceFeatureAvailable(
              props.topLevelInfo.workspace,
              WorkspaceFeature.SCHEDULE,
            ) && (
              <InlineRowField id="calendar" label="Calendar" row={calendar}>
                <SchedulingParamsBlock
                  hideLabel
                  inputsEnabled={enabled}
                  schedulingParams={{
                    schedulability: calendar.value.schedulability,
                    event_duration_mins: calendar.value.eventDurationMins,
                    event_count: calendar.value.eventCount,
                  }}
                  difficulty={difficulty.value}
                  onChange={(value) =>
                    calendar.commit(value, TYPING_SAVE_AFTER_MS)
                  }
                />
              </InlineRowField>
            )}
          </>
        )}
      </Stack>
    </StrataSection>
  );
}

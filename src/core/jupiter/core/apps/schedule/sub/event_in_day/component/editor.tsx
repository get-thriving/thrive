import type {
  Contact,
  Location,
  ScheduleEventInDay,
  ScheduleStreamSummary,
  Tag,
  TimeEventInDayBlock,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
import type { JSX } from "react";
import { useEffect, useRef } from "react";

import { entityLinkStd } from "#/core/common/entity-link";
import { TimeEventBuffersEditor } from "#/core/common/sub/time_events/component/buffers-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import type { ActionResult } from "#/core/infra/action-result";
import { FieldError } from "#/core/infra/component/errors";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { ScheduleStreamSelect } from "#/core/apps/schedule/component/select";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";

/** How long a number box waits after the last change before it saves. */
const TYPING_SAVE_AFTER_MS = 600;

/** When an event starts, in the user's time zone: one row, as one time. */
export interface InDayStartValue {
  startDate: string;
  startTimeInDay: string;
}

/** The buffers around an event, in minutes: none is null. */
export interface InDayBuffersValue {
  before: number | null;
  after: number | null;
}

/** Why a start would be refused, before it is sent. */
export function inDayStartProblem(value: InDayStartValue): string | null {
  if (value.startDate === "" || value.startTimeInDay === "") {
    return "An event needs a start date and time";
  }
  return null;
}

/** Why a duration would be refused, before it is sent. */
export function inDayDurationProblem(value: number | null): string | null {
  if (value === null) {
    return "An event needs a duration";
  }
  if (value < 1) {
    return "An event lasts at least a minute";
  }
  return null;
}

function bufferField(value: number | null): string {
  return value === null ? "" : String(value);
}

interface ScheduleEventInDayEditorProps {
  /** The page whose action takes the rows; none where it is only shown. */
  action?: string;
  scheduleEventInDay: ScheduleEventInDay;
  timeEventInDayBlock: TimeEventInDayBlock;
  allScheduleStreams: Array<ScheduleStreamSummary>;
  tags: Array<Tag>;
  contacts: Array<Contact>;
  location?: Location | null;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
  corePropertyEditable: boolean;
  topLevelInfo: TopLevelInfo;
  /** What the WebAPI said of a change of stream. */
  actionResult?: ActionResult<unknown>;
  entityOwnerRefId?: string;
  /** The start as saved, in the user's time zone. */
  startDate: string;
  startTimeInDay: string;
  durationMins: number;
  bufferBeforeMins: number | null;
  bufferAfterMins: number | null;
  /**
   * A start the calendar asks for, when a slot of it is double clicked: the
   * start row takes it, and saves. The one the editor opens with is not
   * taken, as it may be left in the query from before.
   */
  calendarStart?: InDayStartValue | null;
  actions?: JSX.Element;
}

/**
 * An in-day event's properties, edited in place (ADR 0029): a row a save,
 * with no Save. Its start date and time are one row, as they are one time in
 * the user's time zone. Moving it to another stream stays a command.
 */
export function ScheduleEventInDayEditor(props: ScheduleEventInDayEditorProps) {
  const isBigScreen = useBigScreen();
  const {
    scheduleEventInDay,
    tags,
    contacts,
    location,
    allTags,
    allContacts,
    allScheduleStreams,
  } = props;
  const action = props.action ?? "";
  const editable = props.inputsEnabled && props.corePropertyEditable;
  const timezone = props.topLevelInfo.user.timezone;

  const start = useInlineRow({
    action,
    row: "start",
    saved: {
      startDate: props.startDate,
      startTimeInDay: props.startTimeInDay,
    } as InDayStartValue,
    toFields: (value: InDayStartValue) => ({
      startDate: value.startDate,
      startTimeInDay: value.startTimeInDay,
      userTimezone: timezone,
    }),
    validate: inDayStartProblem,
  });
  const duration = useInlineRow<number | null>({
    action,
    row: "duration",
    saved: props.durationMins,
    toFields: (value) => ({ durationMins: String(value) }),
    validate: inDayDurationProblem,
  });
  const buffers = useInlineRow({
    action,
    row: "buffers",
    saved: {
      before: props.bufferBeforeMins,
      after: props.bufferAfterMins,
    } as InDayBuffersValue,
    toFields: (value: InDayBuffersValue) => ({
      bufferBeforeMins: bufferField(value.before),
      bufferAfterMins: bufferField(value.after),
    }),
  });

  // A slot double clicked on the calendar moves the event there.
  const calendarKey = props.calendarStart
    ? JSON.stringify({
        startDate: props.calendarStart.startDate,
        startTimeInDay: props.calendarStart.startTimeInDay,
      })
    : null;
  const openedWith = useRef<string | null>(calendarKey);
  const startRef = useRef(start);
  startRef.current = start;
  useEffect(() => {
    if (calendarKey === null || calendarKey === openedWith.current) {
      return;
    }
    openedWith.current = null;
    startRef.current.commit(JSON.parse(calendarKey) as InDayStartValue);
  }, [calendarKey]);

  const allScheduleStreamsByRefId = new Map(
    allScheduleStreams.map((st) => [st.ref_id, st]),
  );
  const selectedScheduleStream = allScheduleStreamsByRefId.get(
    scheduleEventInDay.schedule_stream_ref_id,
  );

  return (
    <>
      <StrataSection
        fixed
        id="schedule-event-in-day-properties"
        title="Properties"
        actions={
          props.actions ?? (
            <SectionActions
              id="schedule-event-in-day-properties"
              topLevelInfo={props.topLevelInfo}
              inputsEnabled={props.inputsEnabled}
              actions={[
                ActionSingle({
                  id: "schedule-event-in-day-change-stream",
                  text: "Change Stream",
                  value: "change-schedule-stream",
                  disabled: !props.corePropertyEditable,
                }),
              ]}
            />
          )
        }
      >
        <FormControl fullWidth>
          <InputLabel id="scheduleStreamRefId">Schedule Stream</InputLabel>
          {selectedScheduleStream ? (
            <ScheduleStreamSelect
              labelId="scheduleStreamRefId"
              label="Schedule Stream"
              name="scheduleStreamRefId"
              readOnly={!editable}
              allScheduleStreams={allScheduleStreams}
              defaultValue={selectedScheduleStream}
            />
          ) : (
            <OutlinedInput
              label="Schedule Stream"
              readOnly
              disabled
              value="—"
            />
          )}
          <FieldError
            actionResult={props.actionResult}
            fieldName="/schedule_stream_ref_id"
          />
        </FormControl>

        <InlineTextRow
          action={action}
          row="name"
          field="name"
          label="Name"
          saved={scheduleEventInDay.name}
          inputsEnabled={editable}
          validate={needsText("An event needs a name")}
        />

        <Stack
          direction={isBigScreen ? "row" : "column"}
          useFlexGap
          sx={{
            gap: 2,
          }}
        >
          <FormControl fullWidth sx={{ flexGrow: 1, minWidth: 0 }}>
            <TagsEditor
              name="tags_names"
              allTags={allTags}
              defaultValue={tags.map((t) => t.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={entityLinkStd(
                NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
                scheduleEventInDay.ref_id,
              )}
              entityOwnerRefId={props.entityOwnerRefId}
              aloneOnLine={!isBigScreen}
            />
          </FormControl>

          <FormControl fullWidth sx={{ flexGrow: 1, minWidth: 0 }}>
            <ContactsEditor
              name="contacts_names"
              allContacts={allContacts}
              defaultValue={contacts.map((contact) => contact.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={entityLinkStd(
                NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
                scheduleEventInDay.ref_id,
              )}
              entityOwnerRefId={props.entityOwnerRefId}
              aloneOnLine={!isBigScreen}
            />
          </FormControl>

          <FormControl fullWidth sx={{ flexGrow: 1, minWidth: 0 }}>
            <LocationsEditor
              name="locations"
              linkedLocation={location}
              inputsEnabled={props.inputsEnabled}
              owner={entityLinkStd(
                NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
                scheduleEventInDay.ref_id,
              )}
              entityOwnerRefId={props.entityOwnerRefId}
              aloneOnLine={!isBigScreen}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="start" label="Start" row={start}>
          <Stack
            direction="row"
            useFlexGap
            sx={{
              gap: 2,
            }}
          >
            <OutlinedInput
              id="startDate-input"
              type="date"
              name="startDate"
              fullWidth
              inputProps={{ "aria-label": "Start Date" }}
              readOnly={!editable}
              disabled={!editable}
              value={start.value.startDate}
              onChange={(e) =>
                start.commit({ ...start.value, startDate: e.target.value })
              }
            />

            <OutlinedInput
              id="startTimeInDay-input"
              type="time"
              name="startTimeInDay"
              fullWidth
              inputProps={{ "aria-label": "Start Time" }}
              readOnly={!editable}
              disabled={!editable}
              value={start.value.startTimeInDay}
              onChange={(e) =>
                start.commit(
                  { ...start.value, startTimeInDay: e.target.value },
                  TYPING_SAVE_AFTER_MS,
                )
              }
            />
          </Stack>
        </InlineRowField>

        <InlineRowField id="duration" label="Duration" row={duration}>
          <DurationMinsSelect
            name="durationMins"
            inputsEnabled={editable}
            value={duration.value}
            onChange={(value) => duration.commit(value, TYPING_SAVE_AFTER_MS)}
          />
        </InlineRowField>

        <InlineRowField id="buffers" label="Buffers" row={buffers}>
          <Stack spacing={1}>
            <TimeEventBuffersEditor
              inputsEnabled={editable}
              bufferBeforeMins={buffers.value.before}
              bufferAfterMins={buffers.value.after}
              onBufferBeforeMinsChange={(before) =>
                buffers.commit(
                  { ...buffers.value, before },
                  TYPING_SAVE_AFTER_MS,
                )
              }
              onBufferAfterMinsChange={(after) =>
                buffers.commit(
                  { ...buffers.value, after },
                  TYPING_SAVE_AFTER_MS,
                )
              }
            />
          </Stack>
        </InlineRowField>
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

import type { TimeEventInDayBlock, Timezone } from "@jupiter/webapi-client";
import {
  Box,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type { ReactElement, ReactNode } from "react";
import { useEffect, useRef } from "react";

import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";
import { TimeEventBuffersEditor } from "#/core/common/sub/time_events/component/buffers-editor";
import { TimeEventParamsSource } from "#/core/common/sub/time_events/component/params-source";
import { timeEventInDayBlockParamsToTimezone } from "#/core/common/sub/time_events/time-event";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

/** How long a typed box waits after the last change before it saves. */
const TYPING_SAVE_AFTER_MS = 600;

/** When a time block starts, in the user's time zone: one row, as one time. */
export interface InDayBlockStartValue {
  startDate: string;
  startTimeInDay: string;
}

/** The buffers around a time block, in minutes: none is null. */
export interface InDayBlockBuffersValue {
  before: number | null;
  after: number | null;
}

/** Why a start would be refused, before it is sent. */
export function inDayBlockStartProblem(
  value: InDayBlockStartValue,
): string | null {
  if (value.startDate === "" || value.startTimeInDay === "") {
    return "A time block needs a start date and time";
  }
  return null;
}

/** Why a duration would be refused, before it is sent. */
export function inDayBlockDurationProblem(value: number | null): string | null {
  if (value === null) {
    return "A time block needs a duration";
  }
  if (value < 1) {
    return "A time block lasts at least a minute";
  }
  return null;
}

function bufferField(value: number | null): string {
  return value === null ? "" : String(value);
}

/** Where a time block's page is, which takes its rows. */
export function timeEventInDayBlockLocation(refId: string): string {
  return `/app/workspace/calendar/time-event/in-day-block/${refId}`;
}

interface TimeEventInDayBlockInlineEditorProps {
  /** The page whose action takes the rows: the time block's own page. */
  action: string;
  title: string;
  /** The name of what the block is for: it is not the block's to change. */
  name: string;
  /** Shown beside the name, like a link to what the block is for. */
  nameAdornment?: ReactNode;
  inDayBlock: TimeEventInDayBlock;
  timezone: Timezone;
  inputsEnabled: boolean;
  actions?: ReactElement;
  /**
   * A start and a duration the calendar asks for, when the block is dragged or
   * a slot of it is double clicked: the rows take them, and save. The ones the
   * editor opens with are not taken, as they may be left in the query from
   * before.
   */
  calendarStart?: InDayBlockStartValue | null;
  calendarDurationMins?: number | null;
}

/**
 * A time block's properties, edited in place (ADR 0029): its start, its
 * duration and its buffers are a row each, and save as they change. Its start
 * date and time are one row, as they are one time in the user's time zone.
 */
export function TimeEventInDayBlockInlineEditor(
  props: TimeEventInDayBlockInlineEditorProps,
) {
  const { inDayBlock, timezone } = props;
  const blockParamsInTz = timeEventInDayBlockParamsToTimezone(
    {
      startDate: inDayBlock.start_date,
      startTimeInDay: inDayBlock.start_time_in_day,
    },
    timezone,
  );

  const start = useInlineRow({
    action: props.action,
    row: "start",
    saved: {
      startDate: blockParamsInTz.startDate,
      startTimeInDay: blockParamsInTz.startTimeInDay ?? "",
    } as InDayBlockStartValue,
    toFields: (value: InDayBlockStartValue) => ({
      startDate: value.startDate,
      startTimeInDay: value.startTimeInDay,
      userTimezone: timezone,
    }),
    validate: inDayBlockStartProblem,
  });
  const duration = useInlineRow<number | null>({
    action: props.action,
    row: "duration",
    saved: inDayBlock.duration_mins,
    toFields: (value) => ({ durationMins: String(value) }),
    validate: inDayBlockDurationProblem,
  });
  const buffers = useInlineRow({
    action: props.action,
    row: "buffers",
    saved: {
      before: inDayBlock.buffer_before_mins ?? null,
      after: inDayBlock.buffer_after_mins ?? null,
    } as InDayBlockBuffersValue,
    toFields: (value: InDayBlockBuffersValue) => ({
      bufferBeforeMins: bufferField(value.before),
      bufferAfterMins: bufferField(value.after),
    }),
  });

  // The calendar moves the block or stretches it: the rows save that.
  const calendarStartKey = props.calendarStart
    ? JSON.stringify({
        startDate: props.calendarStart.startDate,
        startTimeInDay: props.calendarStart.startTimeInDay,
      })
    : null;
  const calendarDuration = props.calendarDurationMins ?? null;
  const openedWithStart = useRef<string | null>(calendarStartKey);
  const openedWithDuration = useRef<number | null>(calendarDuration);
  const startRef = useRef(start);
  startRef.current = start;
  const durationRef = useRef(duration);
  durationRef.current = duration;
  useEffect(() => {
    if (
      calendarStartKey === null ||
      calendarStartKey === openedWithStart.current
    ) {
      return;
    }
    openedWithStart.current = null;
    startRef.current.commit(
      JSON.parse(calendarStartKey) as InDayBlockStartValue,
    );
  }, [calendarStartKey]);
  useEffect(() => {
    if (
      calendarDuration === null ||
      calendarDuration === openedWithDuration.current
    ) {
      return;
    }
    openedWithDuration.current = null;
    durationRef.current.commit(calendarDuration);
  }, [calendarDuration]);

  return (
    <>
      <TimeEventParamsSource
        startDate={blockParamsInTz.startDate}
        startTimeInDay={blockParamsInTz.startTimeInDay!}
        durationMins={inDayBlock.duration_mins}
      />
      <StrataSection
        fixed
        id="time-event-in-day-block-properties"
        title={props.title}
        actions={props.actions}
      >
        <Box sx={{ display: "flex", flexDirection: "row", gap: "0.25rem" }}>
          <FormControl fullWidth>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              readOnly={true}
              value={props.name}
            />
          </FormControl>
          {props.nameAdornment}
        </Box>

        <InlineRowField id="start" label="Start" row={start}>
          <Stack direction="row" useFlexGap sx={{ gap: 2 }}>
            <OutlinedInput
              id="startDate-input"
              type="date"
              name="startDate"
              fullWidth
              inputProps={{ "aria-label": "Start Date" }}
              disabled={!props.inputsEnabled}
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
              disabled={!props.inputsEnabled}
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
            inputsEnabled={props.inputsEnabled}
            value={duration.value}
            onChange={(value) => duration.commit(value, TYPING_SAVE_AFTER_MS)}
          />
        </InlineRowField>

        <InlineRowField id="buffers" label="Buffers" row={buffers}>
          <Stack spacing={1}>
            <TimeEventBuffersEditor
              inputsEnabled={props.inputsEnabled}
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
    </>
  );
}

import type { ComponentProps } from "react";
import { useContext, useMemo } from "react";
import type { Note, ScheduleStreamSummary } from "@jupiter/webapi-client";
import { ScheduleEventInDayEditor } from "@jupiter/core/apps/schedule/sub/event_in_day/component/editor";
import { isCorePropertyEditable } from "@jupiter/core/apps/schedule/sub/event_in_day/root";
import { timeEventInDayBlockParamsToTimezone } from "@jupiter/core/common/sub/time_events/time-event";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";

import { PublishedNote } from "~/rendering/published-note";

type PublishedScheduleEventInDayProps = Pick<
  ComponentProps<typeof ScheduleEventInDayEditor>,
  | "scheduleEventInDay"
  | "timeEventInDayBlock"
  | "tags"
  | "contacts"
  | "location"
> & { scheduleStream: ScheduleStreamSummary; note: Note | null | undefined };

/** A published in-day event, to read only, alone or in its stream. */
export function PublishedScheduleEventInDayView({
  scheduleEventInDay,
  timeEventInDayBlock,
  scheduleStream,
  tags,
  contacts,
  location,
  note,
}: PublishedScheduleEventInDayProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const blockParamsInTz = useMemo(
    () =>
      timeEventInDayBlockParamsToTimezone(
        {
          startDate: timeEventInDayBlock.start_date,
          startTimeInDay: timeEventInDayBlock.start_time_in_day,
        },
        topLevelInfo.user.timezone,
      ),
    [timeEventInDayBlock, topLevelInfo.user.timezone],
  );
  return (
    <>
      <ScheduleEventInDayEditor
        action=""
        scheduleEventInDay={scheduleEventInDay}
        timeEventInDayBlock={timeEventInDayBlock}
        allScheduleStreams={[scheduleStream]}
        tags={tags}
        contacts={contacts}
        location={location}
        allTags={tags}
        allContacts={contacts}
        inputsEnabled={false}
        corePropertyEditable={isCorePropertyEditable(scheduleEventInDay)}
        topLevelInfo={topLevelInfo}
        startDate={blockParamsInTz.startDate}
        startTimeInDay={blockParamsInTz.startTimeInDay!}
        durationMins={timeEventInDayBlock.duration_mins}
        bufferBeforeMins={timeEventInDayBlock.buffer_before_mins ?? null}
        bufferAfterMins={timeEventInDayBlock.buffer_after_mins ?? null}
      />
      <PublishedNote note={note} />
    </>
  );
}

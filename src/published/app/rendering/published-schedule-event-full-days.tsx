import type { ComponentProps } from "react";
import { useContext } from "react";
import type { Note, ScheduleStreamSummary } from "@jupiter/webapi-client";
import { ScheduleEventFullDaysEditor } from "@jupiter/core/apps/schedule/sub/event_full_days/component/editor";
import { isCorePropertyEditable } from "@jupiter/core/apps/schedule/sub/event_full_days/root";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";

import { PublishedNote } from "~/rendering/published-note";

type PublishedScheduleEventFullDaysProps = Pick<
  ComponentProps<typeof ScheduleEventFullDaysEditor>,
  | "scheduleEventFullDays"
  | "timeEventFullDaysBlock"
  | "tags"
  | "contacts"
  | "location"
> & { scheduleStream: ScheduleStreamSummary; note: Note | null | undefined };

/** A published full-days event, to read only, alone or in its stream. */
export function PublishedScheduleEventFullDaysView({
  scheduleEventFullDays,
  timeEventFullDaysBlock,
  scheduleStream,
  tags,
  contacts,
  location,
  note,
}: PublishedScheduleEventFullDaysProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  return (
    <>
      <ScheduleEventFullDaysEditor
        action=""
        scheduleEventFullDays={scheduleEventFullDays}
        timeEventFullDaysBlock={timeEventFullDaysBlock}
        allScheduleStreams={[scheduleStream]}
        tags={tags}
        contacts={contacts}
        location={location}
        allTags={tags}
        allContacts={contacts}
        inputsEnabled={false}
        corePropertyEditable={isCorePropertyEditable(scheduleEventFullDays)}
        topLevelInfo={topLevelInfo}
      />
      <PublishedNote note={note} />
    </>
  );
}

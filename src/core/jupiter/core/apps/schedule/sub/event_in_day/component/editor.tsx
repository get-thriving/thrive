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

import { entityLinkStd } from "#/core/common/entity-link";
import { TimeEventBuffersEditor } from "#/core/common/sub/time_events/component/buffers-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import type { ActionResult } from "#/core/infra/action-result";
import { FieldError } from "#/core/infra/component/errors";
import {
  ActionMultipleSpread,
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { ScheduleStreamSelect } from "#/core/apps/schedule/component/select";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";

interface ScheduleEventInDayEditorProps {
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
  actionResult?: ActionResult<unknown>;
  entityOwnerRefId?: string;
  startDate: string;
  startTimeInDay: string;
  durationMins: number;
  bufferBeforeMins: number | null;
  bufferAfterMins: number | null;
  onStartDateChange?: (value: string) => void;
  onStartTimeInDayChange?: (value: string) => void;
  onDurationMinsChange?: (value: number) => void;
  onBufferBeforeMinsChange?: (value: number | null) => void;
  onBufferAfterMinsChange?: (value: number | null) => void;
  actions?: JSX.Element;
}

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
    startDate,
    startTimeInDay,
    durationMins,
    bufferBeforeMins,
    bufferAfterMins,
  } = props;
  const editable = props.inputsEnabled && props.corePropertyEditable;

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
                ActionMultipleSpread({
                  actions: [
                    ActionSingle({
                      id: "schedule-event-in-day-update",
                      text: "Save",
                      value: "update",
                      highlight: true,
                      disabled: !props.corePropertyEditable,
                    }),
                    ActionSingle({
                      text: "Change Stream",
                      value: "change-schedule-stream",
                      disabled: !props.corePropertyEditable,
                    }),
                  ],
                }),
              ]}
            />
          )
        }
      >
        <input
          type="hidden"
          name="userTimezone"
          value={props.topLevelInfo.user.timezone}
        />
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

        <FormControl fullWidth={!isBigScreen} sx={{ flexGrow: 1 }}>
          <InputLabel htmlFor="name-input" id="name">
            Name
          </InputLabel>
          <OutlinedInput
            id="name-input"
            label="name"
            name="name"
            readOnly={!editable}
            disabled={!editable}
            defaultValue={scheduleEventInDay.name}
          />
          <FieldError actionResult={props.actionResult} fieldName="/name" />
        </FormControl>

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

        <Stack
          direction="row"
          useFlexGap
          sx={{
            gap: 2,
          }}
        >
          <FormControl fullWidth>
            <InputLabel
              htmlFor="startDate-input"
              id="startDate"
              shrink
              margin="dense"
            >
              Start Date
            </InputLabel>
            <OutlinedInput
              id="startDate-input"
              type="date"
              notched
              label="startDate"
              name="startDate"
              readOnly={!editable}
              disabled={!editable}
              value={startDate}
              onChange={(e) => props.onStartDateChange?.(e.target.value)}
            />

            <FieldError
              actionResult={props.actionResult}
              fieldName="/start_date"
            />
          </FormControl>

          <FormControl fullWidth>
            <InputLabel
              htmlFor="startTimeInDay-input"
              id="startTimeInDay"
              shrink
              margin="dense"
            >
              Start Time
            </InputLabel>
            <OutlinedInput
              id="startTimeInDay-input"
              type="time"
              label="startTimeInDay"
              name="startTimeInDay"
              readOnly={!editable}
              disabled={!editable}
              value={startTimeInDay}
              onChange={(e) => props.onStartTimeInDayChange?.(e.target.value)}
            />

            <FieldError
              actionResult={props.actionResult}
              fieldName="/start_time_in_day"
            />
          </FormControl>
        </Stack>

        <DurationMinsSelect
          name="durationMins"
          inputsEnabled={editable}
          value={durationMins}
          onChange={(newDurationMins) =>
            props.onDurationMinsChange?.(newDurationMins ?? 0)
          }
          actionData={props.actionResult}
          fieldName="/duration_mins"
        />

        <TimeEventBuffersEditor
          inputsEnabled={editable}
          bufferBeforeMins={bufferBeforeMins}
          bufferAfterMins={bufferAfterMins}
          onBufferBeforeMinsChange={props.onBufferBeforeMinsChange}
          onBufferAfterMinsChange={props.onBufferAfterMinsChange}
          actionResult={props.actionResult}
        />
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

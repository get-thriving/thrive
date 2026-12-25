// The form of the pages that make a time block in a day for an entity (a
// habit, a chore, a big plan and so on): the entity's name, when the block
// starts, how long it lasts and its buffers. The page's own action makes it.
import { FormControl, InputLabel, OutlinedInput } from "@mui/material";
import { DateTime } from "luxon";
import { useContext, useEffect, useState } from "react";
import { useActionData, useNavigation, useSearchParams } from "react-router";

import { calendarLeafReturnLocation } from "#/core/apps/calendar/component/calendar-navigation";
import { DurationMinsSelect } from "#/core/common/component/duration-mins-select";
import { TimeEventBuffersEditor } from "#/core/common/sub/time_events/component/buffers-editor";
import { TimeEventParamsSource } from "#/core/common/sub/time_events/component/params-source";
import type { SomeErrorNoData } from "#/core/infra/action-result";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { SectionCard } from "#/core/infra/component/section-card";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

export interface InDayBlockCreatePanelProps {
  /** The name of what the block is for. */
  name: string;
  /** Whether what the block is for is archived, which leaves nothing to do. */
  archived: boolean;
}

export function InDayBlockCreatePanel(props: InDayBlockCreatePanelProps) {
  const actionData = useActionData<SomeErrorNoData>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const navigation = useNavigation();
  const [query] = useSearchParams();

  const inputsEnabled = navigation.state === "idle" && !props.archived;

  const rightNow = DateTime.local({ zone: topLevelInfo.user.timezone });

  const [startDate, setStartDate] = useState(rightNow.toFormat("yyyy-MM-dd"));
  const [startTimeInDay, setStartTimeInDay] = useState(
    rightNow.toFormat("HH:mm"),
  );
  const [durationMins, setDurationMins] = useState(60);
  const [bufferBeforeMins, setBufferBeforeMins] = useState<number | null>(null);
  const [bufferAfterMins, setBufferAfterMins] = useState<number | null>(null);

  useEffect(() => {
    if (query.get("sourceStartDate") && query.get("sourceStartTimeInDay")) {
      setStartDate(query.get("sourceStartDate")!);
      setStartTimeInDay(query.get("sourceStartTimeInDay")!);
    }
    if (query.get("sourceDurationMins")) {
      setDurationMins(parseInt(query.get("sourceDurationMins")!, 10));
    }
  }, [query]);

  return (
    <EntityPanel
      kind="leaf"
      key="time-event-in-day-block/new"
      fakeKey="time-event-in-day-block/new"
      returnLocation={calendarLeafReturnLocation(query)}
      inputsEnabled={inputsEnabled}
    >
      <TimeEventParamsSource
        startDate={startDate}
        startTimeInDay={startTimeInDay}
        durationMins={durationMins}
      />
      <GlobalError actionResult={actionData} />
      <SectionCard
        id="time-event-in-day-block-properties"
        title="Properties"
        actions={
          <SectionActions
            id="time-event-in-day-block-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Create",
                value: "create",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <input
          type="hidden"
          name="userTimezone"
          value={topLevelInfo.user.timezone}
        />

        <FormControl fullWidth>
          <InputLabel htmlFor="name-input" id="name">
            Name
          </InputLabel>
          <OutlinedInput
            id="name-input"
            label="name"
            name="name"
            defaultValue={props.name}
            readOnly={true}
          />
        </FormControl>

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
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />

          <FieldError actionResult={actionData} fieldName="/start_date" />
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
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            value={startTimeInDay}
            onChange={(e) => setStartTimeInDay(e.target.value)}
          />

          <FieldError
            actionResult={actionData}
            fieldName="/start_time_in_day"
          />
        </FormControl>

        <DurationMinsSelect
          name="durationMins"
          inputsEnabled={inputsEnabled}
          value={durationMins}
          onChange={(mins) => setDurationMins(mins ?? 0)}
          actionData={actionData}
          fieldName="/duration_mins"
        />

        <TimeEventBuffersEditor
          inputsEnabled={inputsEnabled}
          bufferBeforeMins={bufferBeforeMins}
          bufferAfterMins={bufferAfterMins}
          onBufferBeforeMinsChange={setBufferBeforeMins}
          onBufferAfterMinsChange={setBufferAfterMins}
          actionResult={actionData}
        />
      </SectionCard>
    </EntityPanel>
  );
}

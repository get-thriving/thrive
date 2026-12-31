import type {
  Contact,
  Location,
  ScheduleEventFullDays,
  ScheduleStreamSummary,
  Tag,
  TimeEventFullDaysBlock,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import {
  Button,
  ButtonGroup,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type { JSX } from "react";

import { entityLinkStd } from "#/core/common/entity-link";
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

/** How long the number box waits after the last key before it saves. */
const TYPING_SAVE_AFTER_MS = 600;

/** The lengths worth one tap; anything else is typed in the box. */
const DURATION_DAYS_PRESETS = [1, 3, 7];

/** Why a start date would be refused, before it is sent. */
export function fullDaysStartDateProblem(value: string): string | null {
  return value === "" ? "An event needs a start date" : null;
}

/** Why a length would be refused, before it is sent: as the WebAPI checks. */
export function fullDaysDurationProblem(value: number | null): string | null {
  if (value === null || Number.isNaN(value)) {
    return "An event needs a length";
  }
  if (value < 1) {
    return "An event lasts at least a day";
  }
  return null;
}

interface ScheduleEventFullDaysEditorProps {
  /** The page whose action takes the rows; none where it is only shown. */
  action?: string;
  scheduleEventFullDays: ScheduleEventFullDays;
  timeEventFullDaysBlock: TimeEventFullDaysBlock;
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
  actions?: JSX.Element;
}

/**
 * A full-days event's properties, edited in place (ADR 0029): a row a save,
 * with no Save. Moving it to another stream stays a command of its own.
 */
export function ScheduleEventFullDaysEditor(
  props: ScheduleEventFullDaysEditorProps,
) {
  const isBigScreen = useBigScreen();
  const {
    scheduleEventFullDays,
    timeEventFullDaysBlock,
    allScheduleStreams,
    tags,
    contacts,
    location,
    allTags,
    allContacts,
  } = props;
  const action = props.action ?? "";
  const editable = props.inputsEnabled && props.corePropertyEditable;

  const startDate = useInlineRow({
    action,
    row: "start-date",
    saved: timeEventFullDaysBlock.start_date as string,
    toFields: (value: string) => ({ startDate: value }),
    validate: fullDaysStartDateProblem,
  });
  const duration = useInlineRow<number | null>({
    action,
    row: "duration",
    saved: timeEventFullDaysBlock.duration_days,
    toFields: (value) => ({ durationDays: String(value) }),
    validate: fullDaysDurationProblem,
  });

  const allScheduleStreamsByRefId = new Map(
    allScheduleStreams.map((st) => [st.ref_id, st]),
  );
  const selectedScheduleStream = allScheduleStreamsByRefId.get(
    scheduleEventFullDays.schedule_stream_ref_id,
  );

  return (
    <>
      <StrataSection
        fixed
        id="schedule-event-full-days-properties"
        title="Properties"
        actions={
          props.actions ?? (
            <SectionActions
              id="schedule-event-full-days-properties"
              topLevelInfo={props.topLevelInfo}
              inputsEnabled={props.inputsEnabled}
              actions={[
                ActionSingle({
                  id: "schedule-event-full-days-change-stream",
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
          saved={scheduleEventFullDays.name}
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
                NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
                scheduleEventFullDays.ref_id,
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
                NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
                scheduleEventFullDays.ref_id,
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
                NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
                scheduleEventFullDays.ref_id,
              )}
              entityOwnerRefId={props.entityOwnerRefId}
              aloneOnLine={!isBigScreen}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="start-date" label="Start Date" row={startDate}>
          <OutlinedInput
            id="startDate-input"
            type="date"
            name="startDate"
            fullWidth
            inputProps={{ "aria-label": "Start Date" }}
            readOnly={!editable}
            disabled={!editable}
            value={startDate.value}
            onChange={(e) => startDate.commit(e.target.value)}
          />
        </InlineRowField>

        <InlineRowField id="duration" label="Duration (Days)" row={duration}>
          <Stack spacing={1.25} direction="row">
            <ButtonGroup variant="outlined" disabled={!editable}>
              {DURATION_DAYS_PRESETS.map((preset) => (
                <Button
                  key={preset}
                  disabled={!editable}
                  variant={duration.value === preset ? "contained" : "outlined"}
                  onClick={() => duration.commit(preset)}
                >
                  {preset}d
                </Button>
              ))}
            </ButtonGroup>

            <OutlinedInput
              id="durationDays-input"
              type="number"
              name="durationDays"
              fullWidth
              inputProps={{ "aria-label": "Duration (Days)", min: 1 }}
              readOnly={!editable}
              disabled={!editable}
              value={duration.value ?? ""}
              onChange={(e) => {
                const parsed = parseInt(e.target.value, 10);
                duration.commit(
                  Number.isNaN(parsed) ? null : parsed,
                  TYPING_SAVE_AFTER_MS,
                );
              }}
            />
          </Stack>
        </InlineRowField>
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

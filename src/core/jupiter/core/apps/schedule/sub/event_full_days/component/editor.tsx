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
import {
  ActionMultipleSpread,
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { ScheduleStreamSelect } from "#/core/apps/schedule/component/select";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface ScheduleEventFullDaysEditorProps {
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
  actionResult?: ActionResult<unknown>;
  entityOwnerRefId?: string;
  durationDays?: number;
  onDurationDaysChange?: (value: number) => void;
  actions?: JSX.Element;
}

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
  const editable = props.inputsEnabled && props.corePropertyEditable;
  const durationDays =
    props.durationDays ?? timeEventFullDaysBlock.duration_days;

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
                ActionMultipleSpread({
                  actions: [
                    ActionSingle({
                      id: "schedule-event-full-days-update",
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

        <Stack
          direction={isBigScreen ? "row" : "column"}
          spacing={1.25}
          useFlexGap
        >
          <FormControl fullWidth={!isBigScreen} sx={{ flexGrow: 1 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              name="name"
              readOnly={!editable}
              disabled={!editable}
              defaultValue={scheduleEventFullDays.name}
            />
            <FieldError actionResult={props.actionResult} fieldName="/name" />
          </FormControl>
        </Stack>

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
            label="Start Date"
            name="startDate"
            readOnly={!editable}
            disabled={!editable}
            defaultValue={timeEventFullDaysBlock.start_date}
          />

          <FieldError
            actionResult={props.actionResult}
            fieldName="/start_date"
          />
        </FormControl>

        <Stack spacing={1.25} direction="row">
          <ButtonGroup variant="outlined" disabled={!editable}>
            <Button
              disabled={!editable}
              variant={durationDays === 1 ? "contained" : "outlined"}
              onClick={() => props.onDurationDaysChange?.(1)}
            >
              1d
            </Button>
            <Button
              disabled={!editable}
              variant={durationDays === 3 ? "contained" : "outlined"}
              onClick={() => props.onDurationDaysChange?.(3)}
            >
              3d
            </Button>
            <Button
              disabled={!editable}
              variant={durationDays === 7 ? "contained" : "outlined"}
              onClick={() => props.onDurationDaysChange?.(7)}
            >
              7d
            </Button>
          </ButtonGroup>

          <FormControl fullWidth>
            <InputLabel
              htmlFor="durationDays-input"
              id="durationDays"
              shrink
              margin="dense"
            >
              Duration (Days)
            </InputLabel>
            <OutlinedInput
              id="durationDays-input"
              type="number"
              label="Duration (Days)"
              name="durationDays"
              readOnly={!editable}
              disabled={!editable}
              value={durationDays}
              onChange={(e) =>
                props.onDurationDaysChange?.(parseInt(e.target.value, 10))
              }
            />

            <FieldError
              actionResult={props.actionResult}
              fieldName="/duration_days"
            />
          </FormControl>
        </Stack>
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

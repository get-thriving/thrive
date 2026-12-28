import type {
  ADate,
  Contact,
  Location,
  Tag,
  Vacation,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { Box, FormControl, OutlinedInput, Stack } from "@mui/material";

import { entityLinkStd } from "#/core/common/entity-link";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsMultiEditor } from "#/core/common/sub/locations/component/locations-multi-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

export interface VacationDatesValue {
  startDate: ADate;
  endDate: ADate;
}

/** Why dates would be refused, before they are sent: as the WebAPI checks. */
export function vacationDatesProblem(value: VacationDatesValue): string | null {
  if (!value.startDate || !value.endDate) {
    return "A vacation needs a start and an end";
  }
  if (value.startDate > value.endDate) {
    return "The start is after the end";
  }
  return null;
}

interface VacationEditorProps {
  /** The page whose action takes the rows. */
  action: string;
  vacation: Vacation;
  tags: Array<Tag>;
  contacts: Array<Contact>;
  locations: Array<Location>;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
}

/**
 * A vacation's properties, edited in place (ADR 0029): a row a save, with no
 * Save. Its start and end are one row, as the WebAPI checks them together.
 */
export function VacationEditor(props: VacationEditorProps) {
  const isBigScreen = useBigScreen();
  const { vacation, tags, contacts, locations, allTags, allContacts } = props;
  const owner = entityLinkStd(NamedEntityTag.VACATION, vacation.ref_id);

  const dates = useInlineRow({
    action: props.action,
    row: "dates",
    saved: {
      startDate: vacation.start_date,
      endDate: vacation.end_date,
    } as VacationDatesValue,
    toFields: (value: VacationDatesValue) => ({
      startDate: value.startDate,
      endDate: value.endDate,
    }),
    validate: vacationDatesProblem,
  });

  return (
    <>
      <StrataSection id="vacation-properties-section" fixed title="Properties">
        <InlineTextRow
          action={props.action}
          row="name"
          field="name"
          label="Name"
          saved={vacation.name}
          inputsEnabled={props.inputsEnabled}
          validate={needsText("A vacation needs a name")}
        />

        <Stack
          direction={isBigScreen ? "row" : "column"}
          useFlexGap
          spacing={1}
        >
          <FormControl sx={{ flexGrow: 2, minWidth: 0 }}>
            <TagsEditor
              name="tags"
              aloneOnLine
              allTags={allTags}
              defaultValue={tags.map((tag) => tag.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 2, minWidth: 0 }}>
            <ContactsEditor
              name="contacts_names"
              aloneOnLine
              allContacts={allContacts}
              defaultValue={contacts.map((contact) => contact.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 2, minWidth: 0 }}>
            <LocationsMultiEditor
              name="locations"
              aloneOnLine
              linkedLocations={locations}
              defaultValue={locations.map((location) => location.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="dates" label="Dates" row={dates}>
          <Box>
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
              <OutlinedInput
                id="startDate-input"
                type="date"
                name="startDate"
                fullWidth
                inputProps={{ "aria-label": "Start Date" }}
                disabled={!props.inputsEnabled}
                value={dates.value.startDate}
                onChange={(e) =>
                  dates.commit({
                    ...dates.value,
                    startDate: e.target.value as ADate,
                  })
                }
              />
              <OutlinedInput
                id="endDate-input"
                type="date"
                name="endDate"
                fullWidth
                inputProps={{ "aria-label": "End Date" }}
                disabled={!props.inputsEnabled}
                value={dates.value.endDate}
                onChange={(e) =>
                  dates.commit({
                    ...dates.value,
                    endDate: e.target.value as ADate,
                  })
                }
              />
            </Stack>
          </Box>
        </InlineRowField>
      </StrataSection>
      <EntityLocationMapSection locations={locations} />
    </>
  );
}

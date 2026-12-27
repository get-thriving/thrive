import type {
  Contact,
  Location,
  SmartListItem,
  Tag,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, FormControlLabel, Stack, Switch } from "@mui/material";

import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

interface SmartListItemEditorProps {
  /** The page whose action takes the rows. */
  action: string;
  item: SmartListItem;
  genericTags: Array<Tag>;
  contacts: Array<Contact>;
  location?: Location | null;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
}

/**
 * A smart list item's properties, edited in place (ADR 0029): its name,
 * whether it is done and its url each save as a row, with no Save.
 */
export function SmartListItemEditor(props: SmartListItemEditorProps) {
  const isBigScreen = useBigScreen();
  const { item, genericTags, contacts, location, allTags, allContacts } = props;
  const owner = entityLinkStd(NamedEntityTag.SMART_LIST_ITEM, item.ref_id);

  const isDone = useInlineRow({
    action: props.action,
    row: "is-done",
    saved: item.is_done,
    toFields: (value: boolean) => ({ isDone: value ? "true" : "false" }),
  });

  return (
    <>
      <StrataSection
        id="smart-list-item-properties-section"
        fixed
        title="Properties"
      >
        <InlineTextRow
          action={props.action}
          row="name"
          field="name"
          label="Name"
          saved={item.name}
          inputsEnabled={props.inputsEnabled}
          validate={needsText("An item needs a name")}
        />

        <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
          <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
            <TagsEditor
              name="generic_tags_names"
              aloneOnLine
              allTags={allTags}
              defaultValue={genericTags.map((t) => t.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
              label="Tags"
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
            <ContactsEditor
              name="contacts_names"
              aloneOnLine
              allContacts={allContacts}
              defaultValue={contacts.map((c) => c.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
              label="Contacts"
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
            <LocationsEditor
              name="locations"
              aloneOnLine
              linkedLocation={location}
              inputsEnabled={props.inputsEnabled}
              owner={owner}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="is-done" label="Is Done" row={isDone}>
          <FormControlLabel
            control={
              <Switch
                name="isDone"
                disabled={!props.inputsEnabled}
                checked={isDone.value}
                onChange={(_, checked) => isDone.commit(checked)}
              />
            }
            label="Is Done"
          />
        </InlineRowField>

        <InlineTextRow
          action={props.action}
          row="url"
          field="url"
          label="Url [Optional]"
          saved={item.url ?? ""}
          inputsEnabled={props.inputsEnabled}
        />
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

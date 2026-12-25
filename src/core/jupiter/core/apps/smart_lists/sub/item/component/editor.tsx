import type {
  Contact,
  Location,
  SmartListItem,
  Tag,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import {
  FormControl,
  FormControlLabel,
  InputLabel,
  OutlinedInput,
  Stack,
  Switch,
} from "@mui/material";

import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsEditor } from "#/core/common/sub/locations/component/locations-editor";
import type { ActionResult } from "#/core/infra/action-result";
import { FieldError } from "#/core/infra/component/errors";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface SmartListItemEditorProps {
  item: SmartListItem;
  genericTags: Array<Tag>;
  contacts: Array<Contact>;
  location?: Location | null;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
  topLevelInfo: TopLevelInfo;
  actionResult?: ActionResult<unknown>;
}

export function SmartListItemEditor(props: SmartListItemEditorProps) {
  const isBigScreen = useBigScreen();
  const { item, genericTags, contacts, location, allTags, allContacts } = props;

  return (
    <>
      <StrataSection
        id="smart-list-item-properties-section"
        fixed
        title="Properties"
        actions={
          props.inputsEnabled ? (
            <SectionActions
              id="smart-list-item-properties"
              topLevelInfo={props.topLevelInfo}
              inputsEnabled={props.inputsEnabled}
              actions={[
                ActionSingle({
                  id: "smart-list-item-update",
                  text: "Save",
                  value: "update",
                  highlight: true,
                }),
              ]}
            />
          ) : undefined
        }
      >
        <Stack direction="row" useFlexGap spacing={1}>
          <FormControl fullWidth sx={{ flexGrow: 1 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="Name"
              defaultValue={item.name}
              name="name"
              readOnly={!props.inputsEnabled}
              disabled={!props.inputsEnabled}
            />

            <FieldError actionResult={props.actionResult} fieldName="/name" />
          </FormControl>
        </Stack>

        <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
          <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
            <TagsEditor
              name="generic_tags_names"
              aloneOnLine
              allTags={allTags}
              defaultValue={genericTags.map((t) => t.ref_id)}
              inputsEnabled={props.inputsEnabled}
              owner={entityLinkStd(NamedEntityTag.SMART_LIST_ITEM, item.ref_id)}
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
              owner={entityLinkStd(NamedEntityTag.SMART_LIST_ITEM, item.ref_id)}
              label="Contacts"
            />
          </FormControl>

          <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
            <LocationsEditor
              name="locations"
              aloneOnLine
              linkedLocation={location}
              inputsEnabled={props.inputsEnabled}
              owner={entityLinkStd(NamedEntityTag.SMART_LIST_ITEM, item.ref_id)}
            />
          </FormControl>
        </Stack>

        <FormControl fullWidth>
          <FormControlLabel
            control={
              <Switch
                name="isDone"
                readOnly={!props.inputsEnabled}
                disabled={!props.inputsEnabled}
                defaultChecked={item.is_done}
              />
            }
            label="Is Done"
          />
          <FieldError actionResult={props.actionResult} fieldName="/is_done" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="url-input" id="url">
            Url [Optional]
          </InputLabel>
          <OutlinedInput
            id="url-input"
            label="Url"
            name="url"
            readOnly={!props.inputsEnabled}
            disabled={!props.inputsEnabled}
            defaultValue={item.url}
          />
          <FieldError actionResult={props.actionResult} fieldName="/url" />
        </FormControl>
      </StrataSection>
      <EntityLocationMapSection location={location} />
    </>
  );
}

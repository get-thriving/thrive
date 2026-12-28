import type {
  Contact,
  Location,
  Tag,
  TravelWish,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import EventAvailableIcon from "@mui/icons-material/EventAvailable";
import { FormControl, Stack } from "@mui/material";

import { entityLinkStd } from "#/core/common/entity-link";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { EntityLocationMapSection } from "#/core/common/sub/locations/component/entity-location-map-section";
import { LocationsMultiEditor } from "#/core/common/sub/locations/component/locations-multi-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import {
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface TravelWishEditorProps {
  /** The page whose action takes the rows. */
  action: string;
  travelWish: TravelWish;
  tags: Array<Tag>;
  contacts: Array<Contact>;
  locations: Array<Location>;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
  topLevelInfo: TopLevelInfo;
}

/**
 * A travel wish's properties, edited in place (ADR 0029): its name saves as
 * a row, with no Save.
 */
export function TravelWishEditor(props: TravelWishEditorProps) {
  const isBigScreen = useBigScreen();
  const { travelWish, tags, contacts, locations, allTags, allContacts } = props;
  const owner = entityLinkStd(NamedEntityTag.TRAVEL_WISH, travelWish.ref_id);

  return (
    <>
      <StrataSection
        id="travel-wish-properties-section"
        fixed
        title="Properties"
        actions={
          <SectionActions
            id="travel-wish-update"
            topLevelInfo={props.topLevelInfo}
            inputsEnabled={props.inputsEnabled}
            actions={[
              NavSingle({
                id: "travel-wish-create-vacation",
                text: "Create vacation",
                link: `/app/workspace/apps/vacations/vacation/new-from-wish?travelWishId=${travelWish.ref_id}`,
                icon: <EventAvailableIcon />,
              }),
            ]}
          />
        }
      >
        <InlineTextRow
          action={props.action}
          row="name"
          field="name"
          label="Name"
          saved={travelWish.name}
          inputsEnabled={props.inputsEnabled}
          validate={needsText("A travel wish needs a name")}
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
      </StrataSection>
      <EntityLocationMapSection locations={locations} />
    </>
  );
}

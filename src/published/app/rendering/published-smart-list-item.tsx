import type { ComponentProps } from "react";
import type { Note } from "@jupiter/webapi-client";
import { SmartListItemEditor } from "@jupiter/core/apps/smart_lists/sub/item/component/editor";

import { PublishedNote } from "~/rendering/published-note";

type PublishedSmartListItemProps = Pick<
  ComponentProps<typeof SmartListItemEditor>,
  "item" | "genericTags" | "contacts" | "location"
> & { note: Note | null | undefined };

/** A published smart list item, to read only, alone or in its list. */
export function PublishedSmartListItemView({
  item,
  genericTags,
  contacts,
  location,
  note,
}: PublishedSmartListItemProps) {
  return (
    <>
      <SmartListItemEditor
        // Read-only: nothing is posted, so the editor needs no action.
        action=""
        item={item}
        genericTags={genericTags}
        contacts={contacts}
        location={location}
        allTags={genericTags}
        allContacts={contacts}
        inputsEnabled={false}
      />
      <PublishedNote note={note} />
    </>
  );
}

import type { ComponentProps } from "react";
import { useContext } from "react";
import type { Note } from "@jupiter/webapi-client";
import { SmartListItemEditor } from "@jupiter/core/apps/smart_lists/sub/item/component/editor";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";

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
  const topLevelInfo = useContext(TopLevelInfoContext);
  return (
    <>
      <SmartListItemEditor
        item={item}
        genericTags={genericTags}
        contacts={contacts}
        location={location}
        allTags={genericTags}
        allContacts={contacts}
        inputsEnabled={false}
        topLevelInfo={topLevelInfo}
      />
      <PublishedNote note={note} />
    </>
  );
}

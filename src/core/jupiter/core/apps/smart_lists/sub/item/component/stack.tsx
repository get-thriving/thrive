import type { SmartListItem } from "@jupiter/webapi-client";

import type { SmartListItemLinks } from "#/core/apps/smart_lists/sub/item/shown";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { ContactTag } from "#/core/common/sub/contacts/component/contact-tag";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import Check from "#/core/infra/component/check";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";

interface SmartListItemStackProps extends SmartListItemLinks {
  items: SmartListItem[];
  linkOf: (item: SmartListItem) => string;
}

/** The items of a smart list, each with whether it is done, its tags and contacts. */
export function SmartListItemStack(props: SmartListItemStackProps) {
  return (
    <EntityStack>
      {props.items.map((item) => (
        <EntityCard
          key={`smart-list-item-${item.ref_id}`}
          entityId={`smart-list-item-${item.ref_id}`}
        >
          <EntityLink to={props.linkOf(item)}>
            <EntityNameComponent name={item.name} />
            <Check isDone={item.is_done} />
            {(props.genericTagsByItemRefId[item.ref_id] ?? []).map((tag) => (
              <TagTag key={tag.ref_id} tag={tag} />
            ))}
            {(props.contactsByItemRefId[item.ref_id] ?? []).map((contact) => (
              <ContactTag key={contact.ref_id} contact={contact} />
            ))}
          </EntityLink>
        </EntityCard>
      ))}
    </EntityStack>
  );
}

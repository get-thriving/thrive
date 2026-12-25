import type { Contact, EntityId, MetricEntry } from "@jupiter/webapi-client";
import { useContext } from "react";

import type {
  MetricEntryChange,
  MetricEntryLinks,
} from "#/core/apps/metrics/sub/entry/history";
import { metricEntryName } from "#/core/apps/metrics/sub/entry/root";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import { ContactTag } from "#/core/common/sub/contacts/component/contact-tag";
import { TagTag } from "#/core/common/sub/tags/component/tag-tag";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface MetricEntryStackProps extends MetricEntryLinks {
  entries: MetricEntry[];
  changes: Map<EntityId, MetricEntryChange>;
  linkOf: (entry: MetricEntry) => string;
}

/**
 * The entries of a metric, each with how it moved from the one before it,
 * when it was collected, and its tags and contacts.
 */
export function MetricEntryStack(props: MetricEntryStackProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);

  return (
    <EntityStack>
      {props.entries.map((entry) => {
        const change = props.changes.get(entry.ref_id);
        return (
          <EntityCard
            entityId={`metric-entry-${entry.ref_id}`}
            key={`metric-entry-${entry.ref_id}`}
          >
            <EntityLink to={props.linkOf(entry)}>
              <EntityNameComponent name={metricEntryName(entry)} />
              {change && (
                <span
                  style={{
                    color: change.good ? "green" : "red",
                    fontWeight: "bold",
                    fontSize: "0.9em",
                    marginLeft: "4px",
                  }}
                >
                  {change.arrow} {change.diff}
                </span>
              )}
              <TimeDiffTag
                today={topLevelInfo.today}
                labelPrefix="Collected"
                collectionTime={entry.collection_time}
              />
              {props.tagsOf(entry).map((tag) => (
                <TagTag key={tag.ref_id} tag={tag} />
              ))}
              {props.contactsOf(entry).map((contact: Contact) => (
                <ContactTag key={contact.ref_id} contact={contact} />
              ))}
            </EntityLink>
          </EntityCard>
        );
      })}
    </EntityStack>
  );
}

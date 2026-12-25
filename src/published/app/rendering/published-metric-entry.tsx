import type { ComponentProps } from "react";
import { useContext } from "react";
import type { Note } from "@jupiter/webapi-client";
import { MetricEntryEditor } from "@jupiter/core/apps/metrics/sub/entry/component/editor";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";

import { PublishedNote } from "~/rendering/published-note";

type PublishedMetricEntryProps = Pick<
  ComponentProps<typeof MetricEntryEditor>,
  "metricEntry" | "tags" | "contacts"
> & { note: Note | null | undefined };

/** A published metric entry, to read only, alone or in its metric. */
export function PublishedMetricEntryView({
  metricEntry,
  tags,
  contacts,
  note,
}: PublishedMetricEntryProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  return (
    <>
      <MetricEntryEditor
        metricEntry={metricEntry}
        tags={tags}
        contacts={contacts}
        allTags={tags}
        allContacts={contacts}
        inputsEnabled={false}
        topLevelInfo={topLevelInfo}
      />
      <PublishedNote note={note} />
    </>
  );
}

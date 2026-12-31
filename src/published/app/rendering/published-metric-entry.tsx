import type { ComponentProps } from "react";
import { useContext } from "react";
import type { Note } from "@jupiter/webapi-client";
import { MetricEntryInlineEditor } from "@jupiter/core/apps/metrics/sub/entry/component/inline-editor";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";

import { PublishedNote } from "~/rendering/published-note";

type PublishedMetricEntryProps = Pick<
  ComponentProps<typeof MetricEntryInlineEditor>,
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
      <MetricEntryInlineEditor
        // Read only: nothing posts its rows.
        action=""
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

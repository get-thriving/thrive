import type { Contact, MetricEntry, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";

import {
  metricEntryCollectionTimeProblem,
  metricEntryRowFields,
  metricEntryRowValues,
  metricEntryValueProblem,
} from "#/core/apps/metrics/sub/entry/inline-rows";
import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import { entityLinkStd } from "#/core/common/entity-link";
import { ContactsEditor } from "#/core/common/sub/contacts/component/contacts-editor";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

// How long typing in a box must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface MetricEntryInlineEditorProps {
  /** The entry's own page, whose action takes the rows. */
  action: string;
  metricEntry: MetricEntry;
  tags: Array<Tag>;
  contacts: Array<Contact>;
  allTags: Array<Tag>;
  allContacts: Array<Contact>;
  inputsEnabled: boolean;
  topLevelInfo: TopLevelInfo;
}

/**
 * A metric entry's properties, edited in place (ADR 0029): each row saves on
 * its own when it changes, and says whether it is saved; there is no Save.
 */
export function MetricEntryInlineEditor(props: MetricEntryInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const { metricEntry } = props;
  const saved = metricEntryRowValues(metricEntry);
  const enabled = props.inputsEnabled;
  const owner = entityLinkStd(NamedEntityTag.METRIC_ENTRY, metricEntry.ref_id);

  const collectionTime = useInlineRow({
    action: props.action,
    row: "collection-time",
    saved: saved.collectionTime,
    toFields: metricEntryRowFields.collectionTime,
    validate: metricEntryCollectionTimeProblem,
  });
  const value = useInlineRow({
    action: props.action,
    row: "value",
    saved: saved.value,
    toFields: metricEntryRowFields.value,
    validate: metricEntryValueProblem,
  });

  return (
    <StrataSection
      id="metric-entry-properties-section"
      fixed
      title="Properties"
    >
      <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
        <TimeDiffTag
          today={props.topLevelInfo.today}
          labelPrefix="Collected"
          collectionTime={metricEntry.collection_time}
        />

        <FormControl fullWidth sx={{ flexGrow: 1, minWidth: 0 }}>
          <TagsEditor
            name="tags"
            label={null}
            aloneOnLine
            allTags={props.allTags}
            defaultValue={props.tags.map((tag) => tag.ref_id)}
            inputsEnabled={enabled}
            owner={owner}
          />
        </FormControl>

        <FormControl fullWidth sx={{ flexGrow: 1, minWidth: 0 }}>
          <ContactsEditor
            name="contacts_names"
            label={null}
            aloneOnLine
            allContacts={props.allContacts}
            defaultValue={props.contacts.map((contact) => contact.ref_id)}
            inputsEnabled={enabled}
            owner={owner}
          />
        </FormControl>
      </Stack>

      <InlineRowField
        id="collection-time"
        label="Collection Time"
        row={collectionTime}
      >
        <FormControl fullWidth>
          <OutlinedInput
            id="collectionTime-input"
            type="date"
            inputProps={{ "aria-label": "Collection Time" }}
            name="collectionTime"
            disabled={!enabled}
            value={collectionTime.value}
            onChange={(e) =>
              collectionTime.commit(e.target.value, TYPING_SAVE_AFTER_MS)
            }
          />
        </FormControl>
      </InlineRowField>

      <InlineRowField id="value" label="Value" row={value}>
        <FormControl fullWidth>
          <OutlinedInput
            id="value-input"
            type="number"
            inputProps={{ step: "any", "aria-label": "Value" }}
            name="value"
            disabled={!enabled}
            value={value.value}
            onChange={(e) => value.edit(e.target.value)}
            onBlur={() => value.commit()}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                value.commit();
              }
            }}
          />
        </FormControl>
      </InlineRowField>
    </StrataSection>
  );
}

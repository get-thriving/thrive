import type {
  ADate,
  Journal,
  RecurringTaskPeriod,
  Tag,
  UserLight,
} from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";

import { entityLinkStd } from "#/core/common/entity-link";
import { PeriodSelect } from "#/core/common/component/period-select";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface JournalEditorProps {
  /**
   * The page whose action takes the rows. A published journal has none: it is
   * shown with its inputs off, so it never saves.
   */
  action?: string;
  journal: Journal;
  tags: Array<Tag>;
  allTags: Array<Tag>;
  inputsEnabled: boolean;
  corePropertyEditable: boolean;
  topLevelInfo: TopLevelInfo;
  entityOwner?: UserLight;
}

/**
 * A journal's properties, edited in place (ADR 0029): its date and its
 * period are a row each, and save as they change. Refresh Stats is a command,
 * and keeps its button.
 */
export function JournalEditor(props: JournalEditorProps) {
  const isBigScreen = useBigScreen();
  const { journal, tags, allTags } = props;
  const timeConfigEditable = props.inputsEnabled && props.corePropertyEditable;
  const action = props.action ?? "";

  const rightNow = useInlineRow({
    action,
    row: "right-now",
    saved: journal.right_now,
    toFields: (value: ADate) => ({ rightNow: value }),
    validate: (value: ADate) => (value ? null : "A journal needs a date"),
  });
  const period = useInlineRow({
    action,
    row: "period",
    saved: journal.period,
    toFields: (value: RecurringTaskPeriod) => ({ period: value }),
  });

  return (
    <StrataSection
      id="journal-properties-section"
      fixed
      title="Properties"
      actions={
        <SectionActions
          id="journal-properties"
          topLevelInfo={props.topLevelInfo}
          inputsEnabled={props.inputsEnabled}
          actions={[
            ActionSingle({
              id: "journal-refresh-stats",
              text: "Refresh Stats",
              value: "refresh-stats",
              disabled: !props.inputsEnabled,
            }),
          ]}
        />
      }
    >
      <Stack
        direction={isBigScreen ? "row" : "column"}
        spacing={1.25}
        useFlexGap
      >
        <FormControl fullWidth>
          <InlineRowField id="right-now" label="The Date" row={rightNow}>
            <OutlinedInput
              id="rightNow-input"
              type="date"
              name="rightNow"
              fullWidth
              inputProps={{ "aria-label": "The Date" }}
              disabled={!timeConfigEditable}
              value={rightNow.value}
              onChange={(e) => rightNow.commit(e.target.value as ADate)}
            />
          </InlineRowField>
        </FormControl>

        <FormControl fullWidth>
          <InlineRowField id="period" label="Period" row={period}>
            <PeriodSelect
              labelId="period"
              label="Period"
              name="period"
              inputsEnabled={timeConfigEditable}
              value={period.value}
              onChange={(value) => period.commit(value as RecurringTaskPeriod)}
            />
          </InlineRowField>
        </FormControl>

        <FormControl fullWidth sx={{ minWidth: 0 }}>
          <TagsEditor
            name="tags"
            allTags={allTags}
            defaultValue={tags.map((tag) => tag.ref_id)}
            inputsEnabled={props.inputsEnabled}
            entityOwnerRefId={props.entityOwner?.ref_id}
            owner={entityLinkStd(NamedEntityTag.JOURNAL, journal.ref_id)}
          />
        </FormControl>
      </Stack>
    </StrataSection>
  );
}

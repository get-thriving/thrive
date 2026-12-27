import type { Birthday, Occasion, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { FormControl, OutlinedInput, Stack } from "@mui/material";

import { OccasionKindSelect } from "#/core/apps/prm/sub/person/sub/occasion/components/kind-select";
import {
  occasionDateProblem,
  occasionNameProblem,
  occasionRowFields,
  occasionRowValues,
} from "#/core/apps/prm/sub/person/sub/occasion/inline-rows";
import { occasionKindName } from "#/core/apps/prm/sub/person/sub/occasion/kind";
import { BirthdaySelect } from "#/core/common/component/birthday-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

// How long typing must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface OccasionInlineEditorProps {
  /** The occasion's page, whose action takes the rows. */
  action: string;
  topLevelInfo: TopLevelInfo;
  occasion: Occasion;
  tags: Array<Tag>;
  allTags: Array<Tag>;
  inputsEnabled: boolean;
}

/**
 * An occasion's properties, edited in place (ADR 0029). Each row saves on
 * its own when it changes, and says whether it is saved; there is no Save. A
 * change only changes the occasion: its tasks and calendar blocks follow it
 * when it is synced.
 */
export function OccasionInlineEditor(props: OccasionInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = occasionRowValues(props.occasion);
  const enabled = props.inputsEnabled;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: occasionRowFields.name,
    validate: occasionNameProblem,
  });
  const kind = useInlineRow({
    action: props.action,
    row: "kind",
    saved: saved.kind,
    toFields: occasionRowFields.kind,
  });
  const date = useInlineRow({
    action: props.action,
    row: "date",
    saved: saved.date,
    toFields: occasionRowFields.date,
    validate: occasionDateProblem,
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: occasionRowFields.calendar,
  });

  const summary = occasionKindName(kind.value);

  return (
    <StrataSection
      fixed
      id="occasion-properties"
      title="Properties"
      // Plain text, like the kind: the buttons are in the Sync section.
      summary={
        props.occasion.sync_pending_since ? `${summary} · not synced` : summary
      }
    >
      <Stack spacing={1.5} useFlexGap>
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1.25}>
          <InlineRowField id="name" label="Name" row={name}>
            <OutlinedInput
              id="name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
              disabled={!enabled}
              value={name.value}
              onChange={(e) => name.edit(e.target.value)}
              onBlur={() => name.commit()}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  name.commit();
                }
              }}
            />
          </InlineRowField>

          <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
            <TagsEditor
              name="tags"
              label={null}
              aloneOnLine={!isBigScreen}
              allTags={props.allTags}
              defaultValue={props.tags.map((tag) => tag.ref_id)}
              inputsEnabled={enabled}
              owner={entityLinkStd(
                NamedEntityTag.OCCASION,
                props.occasion.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="kind" label="Kind" row={kind}>
          <OccasionKindSelect
            name="kind"
            defaultValue={kind.value}
            inputsEnabled={enabled}
            onChange={(value) => kind.commit(value)}
          />
        </InlineRowField>

        <InlineRowField id="date" label="Date" row={date}>
          <BirthdaySelect
            name="date"
            initialValue={saved.date as Birthday}
            inputsEnabled={enabled}
            allowNoneBirthday={false}
            onChange={(value) => date.commit(value)}
          />
        </InlineRowField>

        {isWorkspaceFeatureAvailable(
          props.topLevelInfo.workspace,
          WorkspaceFeature.SCHEDULE,
        ) && (
          <InlineRowField id="calendar" label="Calendar" row={calendar}>
            <SchedulingParamsBlock
              hideLabel
              inputsEnabled={enabled}
              schedulingParams={{
                schedulability: calendar.value.schedulability,
                event_duration_mins: calendar.value.eventDurationMins,
                event_count: calendar.value.eventCount,
              }}
              onChange={(value) => calendar.commit(value, TYPING_SAVE_AFTER_MS)}
            />
          </InlineRowField>
        )}
      </Stack>
    </StrataSection>
  );
}

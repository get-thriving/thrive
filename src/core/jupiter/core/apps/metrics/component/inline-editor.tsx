import type { Metric, Tag, UserLight } from "@jupiter/webapi-client";
import {
  NamedEntityTag,
  RecurringTaskPeriod,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import {
  FormControl,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
} from "@mui/material";

import { MetricDirectionSelect } from "#/core/apps/metrics/component/direction-select";
import type { MetricCollectionValue } from "#/core/apps/metrics/inline-rows";
import {
  metricNameProblem,
  metricRowFields,
  metricRowValues,
} from "#/core/apps/metrics/inline-rows";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import { RecurringTaskWindowSelect } from "#/core/common/component/recurring-task-window-select";
import { SchedulingParamsBlock } from "#/core/common/component/scheduling-params-block";
import { entityLinkStd } from "#/core/common/entity-link";
import { periodName } from "#/core/common/recurring-task-period";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { IconSelector } from "#/core/infra/component/icon-selector";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StandardDivider } from "#/core/infra/component/standard-divider";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

// How long typing in a box must stop for before what is typed is saved.
const TYPING_SAVE_AFTER_MS = 600;

interface MetricInlineEditorProps {
  /** The metric's details page, whose action takes the rows. */
  action: string;
  topLevelInfo: TopLevelInfo;
  allTags: Array<Tag>;
  tags: Array<Tag>;
  inputsEnabled: boolean;
  entityOwner?: UserLight;
  metric: Metric;
}

/**
 * A metric's properties, edited in place (ADR 0029). Each row saves on its
 * own when it changes, and says whether it is saved; there is no Save. A
 * change only changes the metric: its collection tasks follow it when it is
 * synced.
 */
export function MetricInlineEditor(props: MetricInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = metricRowValues(props.metric);
  const enabled = props.inputsEnabled;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: metricRowFields.name,
    validate: metricNameProblem,
  });
  const key = useInlineRow({
    action: props.action,
    row: "key",
    saved: saved.key,
    toFields: metricRowFields.key,
  });
  const icon = useInlineRow({
    action: props.action,
    row: "icon",
    saved: saved.icon,
    toFields: metricRowFields.icon,
  });
  const direction = useInlineRow({
    action: props.action,
    row: "direction",
    saved: saved.direction,
    toFields: metricRowFields.direction,
  });
  const collection = useInlineRow({
    action: props.action,
    row: "collection",
    saved: saved.collection,
    toFields: metricRowFields.collection,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: metricRowFields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: metricRowFields.difficulty,
  });
  const taskWindow = useInlineRow({
    action: props.action,
    row: "window",
    saved: saved.window,
    toFields: metricRowFields.window,
  });
  const calendar = useInlineRow({
    action: props.action,
    row: "calendar",
    saved: saved.calendar,
    toFields: metricRowFields.calendar,
  });

  const period = collection.value;
  const collected = period !== "none";
  const summary = collected ? periodName(period) : "Not collected";

  return (
    <StrataSection
      id="metric-properties-section"
      fixed
      title="Properties"
      // Plain text, like the period: the buttons are in the Sync section.
      summary={
        props.metric.sync_pending_since ? `${summary} · not synced` : summary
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
              linkedTags={props.tags}
              defaultValue={props.tags.map((tag) => tag.ref_id)}
              inputsEnabled={enabled}
              entityOwnerRefId={props.entityOwner?.ref_id}
              owner={entityLinkStd(NamedEntityTag.METRIC, props.metric.ref_id)}
            />
          </FormControl>

          <InlineRowField id="key" label="Key" row={key} compact>
            <IsKeySelect
              name="isKey"
              value={key.value}
              inputsEnabled={enabled}
              onChange={(value) => key.commit(value)}
            />
          </InlineRowField>
        </Stack>

        <InlineRowField id="icon" label="Icon" row={icon}>
          <FormControl fullWidth>
            <IconSelector
              readOnly={!enabled}
              defaultIcon={saved.icon}
              onChange={(value) => icon.commit(value)}
            />
          </FormControl>
        </InlineRowField>

        <InlineRowField id="direction" label="Direction" row={direction}>
          <FormControl fullWidth>
            <MetricDirectionSelect
              name="metricDirection"
              defaultValue={direction.value}
              inputsEnabled={enabled}
              onChange={(value) => direction.commit(value)}
            />
          </FormControl>
        </InlineRowField>

        <StandardDivider title="Collection" size="large" />

        <InlineRowField id="collection" label="Period" row={collection}>
          <ToggleButtonGroup
            value={period}
            exclusive
            fullWidth
            size="small"
            aria-label="Period"
            onChange={(_, value: MetricCollectionValue | null) => {
              if (value !== null) {
                collection.commit(value);
              }
            }}
          >
            <ToggleButton value="none" disabled={!enabled}>
              None
            </ToggleButton>
            {Object.values(RecurringTaskPeriod).map((p) => (
              <ToggleButton key={p} value={p} disabled={!enabled}>
                {periodName(p, isBigScreen)}
              </ToggleButton>
            ))}
          </ToggleButtonGroup>
        </InlineRowField>

        {collected && (
          <>
            <InlineRowField id="eisen" label="Eisenhower" row={eisen}>
              <EisenhowerSelect
                name="collectionEisen"
                defaultValue={eisen.value}
                inputsEnabled={enabled}
                onChange={(value) => eisen.commit(value)}
              />
            </InlineRowField>

            <InlineRowField id="difficulty" label="Difficulty" row={difficulty}>
              <DifficultySelect
                name="collectionDifficulty"
                defaultValue={difficulty.value}
                inputsEnabled={enabled}
                onChange={(value) => difficulty.commit(value)}
              />
            </InlineRowField>

            {period !== RecurringTaskPeriod.DAILY && (
              <InlineRowField id="window" label="Window" row={taskWindow}>
                <RecurringTaskWindowSelect
                  id="metric-window"
                  period={period}
                  value={taskWindow.value}
                  inputsEnabled={enabled}
                  onChange={(value) => taskWindow.commit(value)}
                />
              </InlineRowField>
            )}
          </>
        )}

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
              difficulty={difficulty.value}
              onChange={(value) => calendar.commit(value, TYPING_SAVE_AFTER_MS)}
            />
          </InlineRowField>
        )}
      </Stack>
    </StrataSection>
  );
}

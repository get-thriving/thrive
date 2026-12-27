import type {
  ADate,
  InboxTask,
  InboxTaskLoadResult,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import {
  Box,
  Button,
  ButtonGroup,
  FormControl,
  InputLabel,
  OutlinedInput,
  Stack,
} from "@mui/material";
import type { ReactElement } from "react";

import { ChoreStackTag } from "#/core/apps/chores/component/chore-stack-tag";
import { HabitStackTag } from "#/core/apps/habits/component/habit-stack-tag";
import { DifficultySelect } from "#/core/common/component/difficulty-select";
import { EisenhowerSelect } from "#/core/common/component/eisenhower-select";
import { IsKeySelect } from "#/core/common/component/is-key-select";
import {
  inboxTaskDatesProblem,
  inboxTaskNameProblem,
  inboxTaskRowFields,
  inboxTaskRowValues,
} from "#/core/common/sub/inbox_tasks/inline-rows";
import { InboxTaskNamespaceLink } from "#/core/common/sub/inbox_tasks/component/namespace-link";
import { inboxTaskStatusMoves } from "#/core/common/sub/inbox_tasks/component/status-actions";
import { delayedInboxTaskDates } from "#/core/common/sub/inbox_tasks/intents";
import {
  BIG_PLAN,
  parentLinkNamespaceFromEntityLinkWire,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { isInboxTaskCoreFieldEditable } from "#/core/common/sub/inbox_tasks/root";
import { inboxTaskStatusName } from "#/core/common/sub/inbox_tasks/status";
import {
  getSuggestedDatesForInboxTaskActionableDate,
  getSuggestedDatesForInboxTaskDueDate,
} from "#/core/common/suggested-date";
import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { StrataSection } from "#/core/infra/component/strata-section";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import type { TopLevelInfo } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface InboxTaskInlineEditorProps {
  /** The page whose action takes the rows. */
  action: string;
  title?: string;
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  inboxTask: InboxTask;
  inboxTaskInfo: InboxTaskLoadResult;
  /** The section's own actions, if any. */
  actions?: ReactElement;
}

/**
 * An inbox task's properties, edited in place (ADR 0029). Each row saves on
 * its own when it changes; there is no Save. A task its generator owns
 * changes only its status here: the rest is the generator's.
 */
export function InboxTaskInlineEditor(props: InboxTaskInlineEditorProps) {
  const isBigScreen = useBigScreen();
  const saved = inboxTaskRowValues(props.inboxTask);
  const ownerPln = parentLinkNamespaceFromEntityLinkWire(props.inboxTask.owner);
  const coreEditable = isInboxTaskCoreFieldEditable(ownerPln);
  const enabled = props.inputsEnabled;
  const coreEnabled = enabled && coreEditable;

  const name = useInlineRow({
    action: props.action,
    row: "name",
    saved: saved.name,
    toFields: inboxTaskRowFields.name,
    validate: inboxTaskNameProblem,
  });
  const key = useInlineRow({
    action: props.action,
    row: "key",
    saved: saved.key,
    toFields: inboxTaskRowFields.key,
  });
  const status = useInlineRow({
    action: props.action,
    row: "status",
    saved: saved.status,
    toFields: inboxTaskRowFields.status,
  });
  const eisen = useInlineRow({
    action: props.action,
    row: "eisen",
    saved: saved.eisen,
    toFields: inboxTaskRowFields.eisen,
  });
  const difficulty = useInlineRow({
    action: props.action,
    row: "difficulty",
    saved: saved.difficulty,
    toFields: inboxTaskRowFields.difficulty,
  });
  const dates = useInlineRow({
    action: props.action,
    row: "dates",
    saved: saved.dates,
    toFields: inboxTaskRowFields.dates,
    validate: inboxTaskDatesProblem,
  });

  const putOff = (intent: "delay-1-day" | "delay-1-week" | "delay-1-month") =>
    dates.commit(
      delayedInboxTaskDates(
        intent,
        props.topLevelInfo.today,
        dates.value.actionableDate,
        dates.value.dueDate,
      ),
    );

  return (
    <StrataSection
      id="inbox-task-properties-section"
      fixed
      title={props.title ?? "Properties"}
      actions={props.actions}
    >
      <Stack spacing={1.5} useFlexGap>
        <InlineRowField id="name" label="Name" row={name}>
          <Stack direction="row" spacing={1} useFlexGap>
            <OutlinedInput
              id="inbox-task-name-input"
              name="name"
              inputProps={{ "aria-label": "Name" }}
              fullWidth
              disabled={!coreEnabled}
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
            <InlineRowField id="key" label="Key" row={key} compact>
              <IsKeySelect
                name="isKey"
                value={key.value}
                inputsEnabled={coreEnabled}
                onChange={(value) => key.commit(value)}
              />
            </InlineRowField>
          </Stack>
        </InlineRowField>

        <InlineRowField
          id="status"
          label={`Status · ${inboxTaskStatusName(status.value)}`}
          row={status}
        >
          <ButtonGroup fullWidth size="small" disabled={!enabled}>
            {inboxTaskStatusMoves(status.value).map((move, index, moves) => (
              <Button
                key={move.intent}
                variant={
                  moves.length > 1 && index === 0 ? "contained" : "outlined"
                }
                onClick={() => status.commit(move.to)}
              >
                {move.text}
              </Button>
            ))}
          </ButtonGroup>
        </InlineRowField>

        <Stack direction="row" useFlexGap spacing={1}>
          {isWorkspaceFeatureAvailable(
            props.topLevelInfo.workspace,
            WorkspaceFeature.BIG_PLANS,
          ) &&
            ownerPln === BIG_PLAN && (
              <FormControl fullWidth>
                <InputLabel id="bigPlan" htmlFor="bigPlan-input" shrink>
                  Big Plan
                </InputLabel>
                <OutlinedInput
                  id="bigPlan-input"
                  label="Big Plan"
                  readOnly
                  value={props.inboxTaskInfo.big_plan?.name ?? "Unknown"}
                />
              </FormControl>
            )}
          <InboxTaskNamespaceLink inboxTaskResult={props.inboxTaskInfo} />
          {props.inboxTaskInfo.habit_stack && (
            <HabitStackTag habitStack={props.inboxTaskInfo.habit_stack} />
          )}
          {props.inboxTaskInfo.chore_stack && (
            <ChoreStackTag choreStack={props.inboxTaskInfo.chore_stack} />
          )}
        </Stack>

        <InlineRowField id="eisen" label="Eisenhower" row={eisen}>
          <EisenhowerSelect
            name="eisen"
            defaultValue={eisen.value}
            inputsEnabled={coreEnabled}
            onChange={(value) => eisen.commit(value)}
          />
        </InlineRowField>

        <InlineRowField id="difficulty" label="Difficulty" row={difficulty}>
          <DifficultySelect
            name="difficulty"
            defaultValue={difficulty.value}
            inputsEnabled={coreEnabled}
            onChange={(value) => difficulty.commit(value)}
          />
        </InlineRowField>

        <InlineRowField
          id="dates"
          label="Dates"
          row={dates}
          extra={
            <ButtonGroup size="small" disabled={!coreEnabled}>
              <Button
                onClick={() => putOff("delay-1-day")}
                title="Put off by a day"
              >
                +1d
              </Button>
              <Button
                onClick={() => putOff("delay-1-week")}
                title="Put off by a week"
              >
                +1w
              </Button>
              <Button
                onClick={() => putOff("delay-1-month")}
                title="Put off by a month"
              >
                +1m
              </Button>
            </ButtonGroup>
          }
        >
          <Box>
            <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
              <FormControl fullWidth>
                <DateInputWithSuggestions
                  name="actionableDate"
                  label="Actionable from"
                  inputsEnabled={coreEnabled}
                  value={dates.value.actionableDate}
                  onChange={(date) =>
                    dates.commit({
                      ...dates.value,
                      actionableDate: (date as ADate | undefined) || null,
                    })
                  }
                  suggestedDates={getSuggestedDatesForInboxTaskActionableDate(
                    props.topLevelInfo.today,
                    props.inboxTaskInfo.big_plan,
                    props.inboxTaskInfo.time_plan,
                  )}
                />
              </FormControl>
              <FormControl fullWidth>
                <DateInputWithSuggestions
                  name="dueDate"
                  label="Due"
                  inputsEnabled={coreEnabled}
                  value={dates.value.dueDate}
                  onChange={(date) =>
                    dates.commit({
                      ...dates.value,
                      dueDate: (date as ADate | undefined) || null,
                    })
                  }
                  suggestedDates={getSuggestedDatesForInboxTaskDueDate(
                    props.topLevelInfo.today,
                    props.inboxTaskInfo.big_plan,
                    props.inboxTaskInfo.time_plan,
                  )}
                />
              </FormControl>
            </Stack>
          </Box>
        </InlineRowField>
      </Stack>
    </StrataSection>
  );
}

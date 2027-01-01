import type { ADate } from "@jupiter/webapi-client";
import {
  InitiativeBigPlanTarget,
  InitiativeMetricTarget,
  InitiativeShareTarget,
  InitiativeTargetSide,
  InitiativeTimesTarget,
} from "@jupiter/webapi-client";
import { Add, Close } from "@mui/icons-material";
import {
  Alert,
  Button,
  FormControl,
  FormLabel,
  IconButton,
  InputAdornment,
  InputLabel,
  OutlinedInput,
  Stack,
  ToggleButton,
  ToggleButtonGroup,
} from "@mui/material";

import { dayName } from "#/core/apps/initiatives/initiative-date";
import {
  withAnotherCheckpoint,
  withCheckpoint,
  withoutCheckpoint,
  withRecurringKind,
} from "#/core/apps/initiatives/sub/measure/draft-changes";
import type { InitiativeSubjectFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { isRecurringFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import { suggestedTargetDates } from "#/core/apps/initiatives/sub/measure/suggested-dates";
import type {
  InitiativeRange,
  InitiativeTargetDraft,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import {
  holdEnds,
  isPercentTarget,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetHint } from "#/core/apps/initiatives/sub/measure/target-hints";
import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";

interface InitiativeTargetEditorProps {
  facts: InitiativeSubjectFacts;
  range: InitiativeRange;
  today: ADate;
  value: InitiativeTargetDraft;
  inputsEnabled: boolean;
  /** A change, which is one of many to come when something is being typed. */
  onChange: (draft: InitiativeTargetDraft, isTyping: boolean) => void;
}

/** Sets what is wanted of something: how much of it, and by when. */
export function InitiativeTargetEditor(props: InitiativeTargetEditorProps) {
  const { facts, value: draft, range, inputsEnabled } = props;
  const isMetric = draft.kind === InitiativeMetricTarget.kind.METRIC;
  const hasCheckpoints = draft.kind !== InitiativeBigPlanTarget.kind.BIG_PLAN;
  const another = withAnotherCheckpoint(draft, facts, range, props.today);
  const hint = targetHint(facts, draft, range, props.today);
  const held = holdEnds(draft);

  return (
    <Stack spacing={1.5} useFlexGap>
      {isMetric && (
        <Choice
          label="Reach"
          value={draft.side}
          inputsEnabled={inputsEnabled}
          options={[
            [InitiativeTargetSide.AT_MOST, "At most"],
            [InitiativeTargetSide.AT_LEAST, "At least"],
          ]}
          onChange={(side) => props.onChange({ ...draft, side }, false)}
        />
      )}
      {isRecurringFacts(facts) && (
        <Choice
          label="Measure"
          value={draft.kind}
          inputsEnabled={inputsEnabled}
          options={[
            [InitiativeShareTarget.kind.SHARE, "Share of times"],
            [InitiativeTimesTarget.kind.TIMES, "Number of times"],
          ]}
          onChange={(kind) =>
            props.onChange(
              withRecurringKind(
                draft,
                kind as
                  | InitiativeShareTarget.kind.SHARE
                  | InitiativeTimesTarget.kind.TIMES,
                facts,
                range,
              ),
              false,
            )
          }
        />
      )}

      <Stack spacing={1} useFlexGap role="group" aria-label="Checkpoints">
        {draft.checkpoints.map((checkpoint, index) => (
          <Stack
            key={index}
            direction="row"
            spacing={1}
            useFlexGap
            sx={{ alignItems: "center" }}
          >
            {hasCheckpoints && (
              <OutlinedInput
                name={`checkpointValue${index}`}
                inputProps={{
                  "aria-label": `Value ${index + 1}`,
                  inputMode: "decimal",
                }}
                disabled={!inputsEnabled}
                value={checkpoint.value}
                onChange={(event) =>
                  props.onChange(
                    withCheckpoint(draft, index, { value: event.target.value }),
                    true,
                  )
                }
                endAdornment={
                  <InputAdornment position="end">
                    {isPercentTarget(draft.kind)
                      ? "%"
                      : draft.kind === InitiativeTimesTarget.kind.TIMES
                        ? "times"
                        : ""}
                  </InputAdornment>
                }
                sx={{ width: "7.5rem", flexShrink: 0 }}
              />
            )}
            <FormControl sx={{ flexGrow: 1, minWidth: 0 }}>
              <InputLabel
                htmlFor={`checkpointDate${index}-input`}
                shrink
                margin="dense"
              >
                {hasCheckpoints ? "By" : "Done by"}
              </InputLabel>
              <DateInputWithSuggestions
                name={`checkpointDate${index}`}
                label={hasCheckpoints ? "By" : "Done by"}
                inputsEnabled={inputsEnabled}
                value={checkpoint.date}
                onChange={(date) =>
                  props.onChange(
                    withCheckpoint(draft, index, { date: date ?? "" }),
                    true,
                  )
                }
                suggestedDates={suggestedTargetDates(range, props.today)}
              />
            </FormControl>
            {draft.checkpoints.length > 1 && (
              <IconButton
                size="small"
                aria-label={`Remove checkpoint ${index + 1}`}
                disabled={!inputsEnabled}
                onClick={() =>
                  props.onChange(withoutCheckpoint(draft, index), false)
                }
              >
                <Close fontSize="small" />
              </IconButton>
            )}
          </Stack>
        ))}
        {hasCheckpoints && (
          <Button
            size="small"
            variant="outlined"
            startIcon={<Add />}
            disabled={!inputsEnabled || another === null}
            onClick={() => props.onChange(another!, false)}
            sx={{ alignSelf: "flex-start" }}
          >
            Add checkpoint
          </Button>
        )}
      </Stack>

      {isMetric && (
        <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
          <FormLabel htmlFor="initiative-target-hold">Then hold for</FormLabel>
          <OutlinedInput
            id="initiative-target-hold"
            name="holdForMonths"
            placeholder="0"
            inputProps={{ inputMode: "numeric" }}
            disabled={!inputsEnabled}
            value={draft.holdForMonths}
            onChange={(event) => {
              const text = event.target.value.trim();
              props.onChange(
                { ...draft, holdForMonths: text === "0" ? "" : text },
                true,
              );
            }}
            endAdornment={
              <InputAdornment position="end">months</InputAdornment>
            }
            sx={{ width: "8.5rem" }}
          />
          {held !== null && <span>to {dayName(held)}</span>}
        </Stack>
      )}

      {hint !== null && (
        <Alert severity={hint.isWarning ? "warning" : "info"}>
          {hint.text}
        </Alert>
      )}
    </Stack>
  );
}

interface ChoiceProps<K extends string> {
  label: string;
  value: K;
  options: Array<[K, string]>;
  inputsEnabled: boolean;
  onChange: (value: K) => void;
}

function Choice<K extends string>(props: ChoiceProps<K>) {
  return (
    <ToggleButtonGroup
      value={props.value}
      exclusive
      fullWidth
      size="small"
      aria-label={props.label}
      disabled={!props.inputsEnabled}
      onChange={(_, value: K | null) => {
        if (value !== null) {
          props.onChange(value);
        }
      }}
    >
      {props.options.map(([value, text]) => (
        <ToggleButton key={value} value={value}>
          {text}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}

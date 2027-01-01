import type {
  ADate,
  InitiativeCheckpointProgress,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import { InitiativeCheckpointState } from "@jupiter/webapi-client";
import {
  Cancel,
  CheckCircle,
  RadioButtonUnchecked,
  RemoveCircleOutlined,
} from "@mui/icons-material";
import { Box, Button, Stack } from "@mui/material";
import { useState } from "react";
import type { ReactNode } from "react";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { dayNameFrom } from "#/core/apps/initiatives/initiative-date";
import { checkpointWords } from "#/core/apps/initiatives/sub/measure/checkpoint-words";
import { initiativeHoldStep } from "#/core/apps/initiatives/sub/measure/hold-step";
import { initiativeCheckpointStateName } from "#/core/apps/initiatives/sub/measure/progress-state";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetValueName } from "#/core/apps/initiatives/sub/measure/target-words";
import { strataColors } from "#/core/infra/component/strata-tokens";
import { useBigScreen } from "#/core/infra/component/use-big-screen";

interface InitiativeCheckpointsProps {
  entry: InitiativeMeasureEntry;
  range: InitiativeRange;
  today: ADate;
}

/**
 * The checkpoints of an outcome or an effort, when it has several: how each of those
 * that passed went, and when the next is. On a phone it opens with only the next.
 */
export function InitiativeCheckpoints(props: InitiativeCheckpointsProps) {
  const isBigScreen = useBigScreen();
  const [showAll, setShowAll] = useState(false);
  const checkpoints = props.entry.progress?.checkpoints ?? [];
  if (checkpoints.length < 2) {
    return null;
  }
  const next = checkpoints.find(
    ({ state }) => state === InitiativeCheckpointState.NEXT,
  );
  const hold = initiativeHoldStep(props.entry, props.range);
  const shown =
    isBigScreen || showAll
      ? checkpoints
      : [next ?? checkpoints[checkpoints.length - 1]];
  return (
    <Stack
      spacing={0.5}
      sx={{ borderRadius: 1, backgroundColor: strataColors.column, p: 0.75 }}
    >
      <Box
        component="ol"
        aria-label="Checkpoints"
        sx={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(7rem, 1fr))",
          gap: 1,
          listStyle: "none",
          m: 0,
          p: 0,
        }}
      >
        {shown.map((checkpoint) => (
          <Checkpoint
            key={checkpoint.date}
            entry={props.entry}
            checkpoint={checkpoint}
            today={props.today}
          />
        ))}
        {hold !== null && (isBigScreen || showAll) && (
          <Step
            icon={
              hold.isHolding ? (
                <CheckCircle sx={{ ...ICON, color: strataColors.teal }} />
              ) : (
                <RadioButtonUnchecked
                  sx={{ ...ICON, color: strataColors.disabled }}
                />
              )
            }
            what="Hold"
            when={`to ${dayNameFrom(hold.until, props.today)}`}
            how={hold.text}
          />
        )}
      </Box>
      {!isBigScreen && (
        <Button
          size="small"
          aria-expanded={showAll}
          onClick={() => setShowAll(!showAll)}
        >
          {showAll ? "Only the next one" : `All ${checkpoints.length}`}
        </Button>
      )}
    </Stack>
  );
}

interface CheckpointProps {
  entry: InitiativeMeasureEntry;
  today: ADate;
  checkpoint: InitiativeCheckpointProgress;
}

function Checkpoint({ entry, checkpoint, today }: CheckpointProps) {
  const { kind } = entry.measure.target;
  return (
    <Step
      icon={<CheckpointIcon state={checkpoint.state} />}
      what={targetValueName(kind, checkpoint.value)}
      when={`by ${dayNameFrom(checkpoint.date, today)}`}
      how={checkpointWords(kind, checkpoint, today)}
    />
  );
}

const ICON = { fontSize: "1rem", mt: "0.125rem" };

interface StepProps {
  icon: ReactNode;
  what: string;
  when: string;
  how: string;
}

function Step(props: StepProps) {
  return (
    <Stack component="li" direction="row" spacing={0.75}>
      {props.icon}
      <Stack sx={{ minWidth: 0 }}>
        <Box component="span" sx={{ fontWeight: 600 }}>
          {props.what} <InitiativeMetaText>{props.when}</InitiativeMetaText>
        </Box>
        <InitiativeMetaText strong>{props.how}</InitiativeMetaText>
      </Stack>
    </Stack>
  );
}

function CheckpointIcon({ state }: { state: InitiativeCheckpointState }) {
  const title = initiativeCheckpointStateName(state);
  switch (state) {
    case InitiativeCheckpointState.REACHED:
      return (
        <CheckCircle
          titleAccess={title}
          sx={{ ...ICON, color: strataColors.teal }}
        />
      );
    case InitiativeCheckpointState.MISSED:
      return (
        <Cancel
          titleAccess={title}
          sx={{ ...ICON, color: strataColors.coral }}
        />
      );
    case InitiativeCheckpointState.SKIPPED:
      return (
        <RemoveCircleOutlined
          titleAccess={title}
          sx={{ ...ICON, color: strataColors.textFaint }}
        />
      );
    case InitiativeCheckpointState.NEXT:
      return (
        <RadioButtonUnchecked
          titleAccess={title}
          sx={{ ...ICON, color: strataColors.amber }}
        />
      );
    case InitiativeCheckpointState.LATER:
      return (
        <RadioButtonUnchecked
          titleAccess={title}
          sx={{ ...ICON, color: strataColors.disabled }}
        />
      );
  }
}

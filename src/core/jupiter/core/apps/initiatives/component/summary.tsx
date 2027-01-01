import type {
  ADate,
  Initiative,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import { InitiativeProgressState } from "@jupiter/webapi-client";
import { Stack } from "@mui/material";

import { InitiativeTimePassedBar } from "#/core/apps/initiatives/component/time-passed-bar";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { countInitiativeStates } from "#/core/apps/initiatives/standing";
import {
  initiativeProgressStateName,
  initiativeProgressStateTone,
} from "#/core/apps/initiatives/sub/measure/progress-state";
import { strataColors } from "#/core/infra/component/strata-tokens";

interface InitiativeSummaryBarProps {
  initiative: Initiative;
  measures: InitiativeMeasureEntry[];
  today: ADate;
}

// What needs attention is next to the time, and what has nothing to say is left out.
const STATES = [
  InitiativeProgressState.REACHED,
  InitiativeProgressState.HOLDING,
  InitiativeProgressState.ON_TRACK,
  InitiativeProgressState.BEHIND,
  InitiativeProgressState.MISSED,
];

/** The time of an initiative, and how many of its targets are in each state. */
export function InitiativeSummaryBar(props: InitiativeSummaryBarProps) {
  const counts = countInitiativeStates(props.measures);
  return (
    <Stack
      direction="row"
      spacing={1.5}
      useFlexGap
      sx={{
        flexWrap: "wrap",
        alignItems: "center",
        p: 1.25,
        borderRadius: 1,
        backgroundColor: strataColors.column,
      }}
    >
      <InitiativeTimePassedBar
        initiative={props.initiative}
        today={props.today}
      />
      <Stack
        direction="row"
        spacing={0.75}
        useFlexGap
        sx={{ flexWrap: "wrap" }}
      >
        {STATES.filter((state) => counts[state] > 0).map((state) => (
          <InitiativeToneChip
            key={state}
            text={`${counts[state]} ${initiativeProgressStateName(state).toLowerCase()}`}
            tone={initiativeProgressStateTone(state)}
          />
        ))}
      </Stack>
    </Stack>
  );
}

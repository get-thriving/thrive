import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { Box, Stack } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { initiativeToneColors } from "#/core/apps/initiatives/component/tone";
import {
  initiativeProgressStateName,
  initiativeProgressStateTone,
} from "#/core/apps/initiatives/sub/measure/progress-state";

interface InitiativeStateBlocksProps {
  label: string;
  entries: InitiativeMeasureEntry[];
}

/** A block for each of some outcomes or efforts, in the color of how it is going. */
export function InitiativeStateBlocks(props: InitiativeStateBlocksProps) {
  const blocks = props.entries.map(({ measure, progress }) => ({
    refId: measure.ref_id,
    name: progress
      ? initiativeProgressStateName(progress.state).toLowerCase()
      : "not visible",
    color: initiativeToneColors(
      progress ? initiativeProgressStateTone(progress.state) : "neutral",
    ).bar,
  }));
  return (
    <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
      <Box sx={{ width: "3.75rem", flexShrink: 0, lineHeight: 1 }}>
        <InitiativeMetaText>{props.label}</InitiativeMetaText>
      </Box>
      <Box
        role="img"
        aria-label={`${props.label}: ${blocks.map(({ name }) => name).join(", ")}`}
        sx={{ display: "flex", flexWrap: "wrap", gap: "3px" }}
      >
        {blocks.map(({ refId, color }) => (
          <Box
            key={refId}
            sx={{
              width: "1.25rem",
              height: "0.5rem",
              borderRadius: "2px",
              backgroundColor: color,
            }}
          />
        ))}
      </Box>
    </Stack>
  );
}

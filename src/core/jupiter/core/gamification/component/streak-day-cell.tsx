import { Check as CheckIcon } from "@mui/icons-material";
import { Box } from "@mui/material";
import type { CSSProperties } from "react";

import type { StreakDayKind } from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";

// Smaller cells have no room for the check.
const CHECK_FROM_SIZE = 26;

const LOOKS: Record<StreakDayKind, CSSProperties> = {
  habit: { background: strataColors.teal },
  task: {
    background: strataColors.tealTint,
    border: `1.5px solid ${strataColors.teal}`,
  },
  vacation: {
    border: `1px solid ${strataColors.lineStrong}`,
    background: `repeating-linear-gradient(135deg, ${strataColors.lineStrong} 0 1.5px, transparent 1.5px 5px)`,
  },
  missed: { border: `1px solid ${strataColors.lineStrong}` },
  open: {
    border: `1.5px solid ${strataColors.amber}`,
    background: strataColors.amberTint,
  },
  future: { border: `1px dashed ${strataColors.lineStrong}` },
};

interface StreakDayCellProps {
  kind: StreakDayKind;
  size: number;
  isToday?: boolean;
}

/** A day of a streak. What the days say is up to the label around them. */
export function StreakDayCell(props: StreakDayCellProps) {
  return (
    <Box
      data-kind={props.kind}
      sx={{
        width: props.size,
        height: props.size,
        flex: "none",
        boxSizing: "border-box",
        borderRadius: props.size >= CHECK_FROM_SIZE ? "4px" : "3px",
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        ...LOOKS[props.kind],
        ...(props.isToday === true &&
          props.kind !== "open" && {
            outline: `1.5px solid ${strataColors.amber}`,
            outlineOffset: "2px",
          }),
      }}
    >
      {props.kind === "habit" && props.size >= CHECK_FROM_SIZE && (
        <CheckIcon
          sx={{ fontSize: props.size * 0.56, color: strataColors.ground }}
        />
      )}
    </Box>
  );
}

import { Box } from "@mui/material";

import { strataColors } from "#/core/infra/component/strata-tokens";

/** How many days a streak has, as its main number. */
export function StreakDaysText(props: { days: number; size: number }) {
  return (
    <Box sx={{ display: "flex", alignItems: "baseline", gap: "8px" }}>
      <Box
        component="span"
        sx={{
          fontSize: props.size,
          lineHeight: `${props.size + 4}px`,
          fontWeight: 600,
          letterSpacing: "-0.02em",
          fontVariantNumeric: "tabular-nums",
        }}
      >
        {props.days}
      </Box>{" "}
      <Box
        component="span"
        sx={{
          fontSize: 15,
          lineHeight: "20px",
          color: strataColors.textMuted,
        }}
      >
        {props.days === 1 ? "day" : "days"}
      </Box>
    </Box>
  );
}

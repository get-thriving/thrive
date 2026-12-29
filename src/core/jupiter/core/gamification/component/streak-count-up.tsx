import { Box } from "@mui/material";

import { StreakFlame } from "#/core/gamification/component/streak-flame";
import type { StreakLayerState } from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";

const FLAME_SIZE = 132;
const SPARKS = 10;
const SPARKS_DISTANCE = 104;

const COUNT_SX = { gridArea: "1 / 1", display: "block" };

interface StreakCountUpProps {
  /** How many days the streak has now, one more than it had before. */
  days: number;
  /** The inner flame. The outer one is what gets lit. */
  habit: StreakLayerState;
}

/**
 * The flame of the streaks catching fire, and the count of days going up by one.
 * Without motion it is just the flame and the new count.
 */
export function StreakCountUp(props: StreakCountUpProps) {
  return (
    <Box
      component="span"
      sx={{
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        gap: "14px",
        // Only what is seen with no motion is set outside of here.
        "@media (prefers-reduced-motion: no-preference)": {
          "& [data-part=unlit]": {
            animation: "streak-unlit 0.5s ease-in",
          },
          "& [data-part=lit]": {
            animation: "streak-lit 0.6s ease-out 0.3s backwards",
          },
          "& [data-part=spark]": {
            animation: "streak-spark 0.7s ease-out 0.55s",
          },
          "& [data-part=before]": {
            animation: "streak-count-before 0.9s ease-in",
          },
          "& [data-part=now]": {
            animation: "streak-count-now 0.45s ease-out 0.8s backwards",
          },
        },
        "@keyframes streak-unlit": {
          "0%, 70%": { opacity: 1 },
          "100%": { opacity: 0 },
        },
        "@keyframes streak-lit": {
          "0%": { opacity: 0, transform: "scale(0.2)" },
          "60%": { opacity: 1, transform: "scale(1.16)" },
          "80%": { transform: "scale(0.96)" },
          "100%": { transform: "none" },
        },
        "@keyframes streak-spark": {
          "0%": {
            opacity: 1,
            transform: "rotate(var(--angle)) translateY(-40px)",
          },
          "100%": {
            opacity: 0,
            transform: `rotate(var(--angle)) translateY(-${SPARKS_DISTANCE}px)`,
          },
        },
        "@keyframes streak-count-before": {
          "0%, 75%": { opacity: 1, transform: "none" },
          "100%": { opacity: 0, transform: "translateY(-60%)" },
        },
        "@keyframes streak-count-now": {
          "0%": { opacity: 0, transform: "translateY(60%)" },
          "70%": { opacity: 1, transform: "translateY(-6%) scale(1.08)" },
          "100%": { transform: "none" },
        },
      }}
    >
      <Box
        component="span"
        aria-hidden="true"
        sx={{
          position: "relative",
          display: "grid",
          placeItems: "center",
          "& > *": { gridArea: "1 / 1" },
        }}
      >
        {Array.from({ length: SPARKS }, (_, idx) => (
          <Box
            key={idx}
            component="span"
            data-part="spark"
            style={{ "--angle": `${(idx * 360) / SPARKS}deg` } as object}
            sx={{
              width: 6,
              height: 14,
              borderRadius: "3px",
              backgroundColor: strataColors.amber,
              opacity: 0,
            }}
          />
        ))}
        <Box component="span" data-part="unlit" sx={{ opacity: 0 }}>
          <StreakFlame size={FLAME_SIZE} task="open" habit="open" />
        </Box>
        <Box
          component="span"
          data-part="lit"
          sx={{ transformOrigin: "50% 85%" }}
        >
          <StreakFlame size={FLAME_SIZE} task="lit" habit={props.habit} />
        </Box>
      </Box>
      <Box
        component="span"
        sx={{
          display: "grid",
          justifyItems: "center",
          fontSize: 72,
          lineHeight: "76px",
          fontWeight: 600,
          letterSpacing: "-0.02em",
          fontVariantNumeric: "tabular-nums",
        }}
      >
        <Box
          component="span"
          aria-hidden="true"
          data-part="before"
          sx={{ ...COUNT_SX, opacity: 0 }}
        >
          {props.days - 1}
        </Box>
        <Box component="span" data-part="now" sx={COUNT_SX}>
          {props.days}
        </Box>
      </Box>
    </Box>
  );
}

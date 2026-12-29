import { Box } from "@mui/material";

import { StreakDayCell } from "#/core/gamification/component/streak-day-cell";
import type { StreakDayKind } from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";

/** What the looks of the days of the streaks mean. */
export function StreakLegend(props: { withHabits: boolean }) {
  const items: [StreakDayKind, string][] = props.withHabits
    ? [
        ["habit", "Habit done"],
        ["task", "Task done"],
        ["vacation", "Vacation"],
        ["missed", "Missed"],
      ]
    : [
        ["habit", "Task done"],
        ["vacation", "Vacation"],
        ["missed", "Missed"],
      ];
  return (
    <Box sx={{ display: "flex", flexWrap: "wrap", gap: "6px 16px" }}>
      {items.map(([kind, name]) => (
        <Box
          key={kind}
          sx={{
            display: "flex",
            alignItems: "center",
            gap: "6px",
            fontSize: 12,
            lineHeight: "16px",
            color: strataColors.textMuted,
          }}
        >
          <StreakDayCell kind={kind} size={12} />
          <span>{name}</span>
        </Box>
      ))}
    </Box>
  );
}

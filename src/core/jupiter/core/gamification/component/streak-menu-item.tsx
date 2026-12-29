import type { UserStreakOverview } from "@jupiter/webapi-client";
import { Box, ListItemIcon, MenuItem } from "@mui/material";
import { Fragment, useContext } from "react";
import { Link } from "react-router";

import { StreakFlame } from "#/core/gamification/component/streak-flame";
import {
  streakDays,
  streakLayerState,
  streakOverviewOn,
} from "#/core/gamification/streaks";
import { strataColors } from "#/core/infra/component/strata-tokens";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

interface StreakMenuItemProps {
  overview: UserStreakOverview;
  onClick: () => void;
}

/** The streaks in the account menu, which lead to the page about them. */
export function StreakMenuItem({
  overview: loadedOverview,
  onClick,
  // What the menu hands its items, for the keyboard to move between them.
  ...menuProps
}: StreakMenuItemProps) {
  const { today } = useContext(TopLevelInfoContext);
  const overview = streakOverviewOn(loadedOverview, today);
  const { any_task: anyTask, any_habit: anyHabit } = overview;
  const rows = [{ name: "Any task", days: streakDays(anyTask) }];
  if (anyHabit) {
    rows.push({ name: "Any habit", days: streakDays(anyHabit) });
  }
  return (
    <MenuItem
      {...menuProps}
      to="/app/workspace/gamification"
      component={Link}
      onClick={onClick}
    >
      <ListItemIcon>
        <StreakFlame
          size={22}
          task={streakLayerState(anyTask, overview)}
          habit={streakLayerState(anyHabit ?? anyTask, overview)}
        />
      </ListItemIcon>
      <Box
        sx={{
          display: "grid",
          gridTemplateColumns: "auto auto 1fr",
          columnGap: "8px",
          color: strataColors.textMuted,
        }}
      >
        {rows.map(({ name, days }) => (
          <Fragment key={name}>
            <span>{name}</span>{" "}
            <Box
              component="span"
              sx={{
                textAlign: "right",
                fontWeight: 600,
                fontVariantNumeric: "tabular-nums",
                color: strataColors.text,
              }}
            >
              {days}
            </Box>{" "}
            <span>{days === 1 ? "day" : "days"}</span>{" "}
          </Fragment>
        ))}
      </Box>
    </MenuItem>
  );
}

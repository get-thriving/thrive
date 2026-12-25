import type { Habit } from "@jupiter/webapi-client";
import { Alert, Button } from "@mui/material";
import { Link } from "react-router";

/**
 * On a task of a habit edited since its tasks were made (ADR 0029): the task
 * may not have what the habit has now, until the habit is synced. Nothing
 * when the habit is in sync, or when there is none.
 */
export function HabitSyncBanner(props: { habit?: Habit | null }) {
  const habit = props.habit;
  if (!habit?.sync_pending_since) {
    return null;
  }
  return (
    <Alert
      id="habit-sync-banner"
      severity="warning"
      variant="outlined"
      sx={{ mb: 1 }}
      action={
        <Button
          component={Link}
          to={`/app/workspace/apps/habits/habits/${habit.ref_id}`}
          size="small"
          color="inherit"
        >
          Go to habit
        </Button>
      }
    >
      Its habit, {habit.name}, was edited since this task was made. Sync the
      habit to bring the task in line with it.
    </Alert>
  );
}

import type { Habit } from "@jupiter/webapi-client";
import { Chip, Tooltip } from "@mui/material";

/**
 * Says, where a habit is named, that its inbox tasks are not made from it as
 * it is: it was edited and not synced since (ADR 0029). Nothing otherwise.
 */
export function HabitSyncChip(props: { habit: Habit; size?: "small" }) {
  if (!props.habit.sync_pending_since) {
    return null;
  }
  return (
    <Tooltip title="Edited since its tasks were made: sync it to update them">
      <Chip
        size={props.size ?? "small"}
        color="warning"
        variant="outlined"
        label="Not synced"
        data-habit-sync-pending={props.habit.ref_id}
      />
    </Tooltip>
  );
}

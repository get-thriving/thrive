import { Chip, Tooltip } from "@mui/material";

/**
 * Says, where an entity that makes inbox tasks is named, that its tasks are
 * not made from it as it is: it was edited and not synced since (ADR 0029).
 * Nothing otherwise. It is marked `data-<kind>-sync-pending=<ref id>`.
 */
export function SyncChip(props: {
  kind: string;
  entity: { ref_id: string; sync_pending_since?: string | null };
  size?: "small";
}) {
  if (!props.entity.sync_pending_since) {
    return null;
  }
  const mark = { [`data-${props.kind}-sync-pending`]: props.entity.ref_id };
  return (
    <Tooltip title="Edited since its tasks were made: sync it to update them">
      <Chip
        size={props.size ?? "small"}
        color="warning"
        variant="outlined"
        label="Not synced"
        {...mark}
      />
    </Tooltip>
  );
}

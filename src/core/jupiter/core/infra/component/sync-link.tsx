import { Sync as SyncIcon } from "@mui/icons-material";
import { Badge, IconButton, Tooltip } from "@mui/material";
import { Link } from "react-router";

interface SyncLinkProps {
  /** How many entities were edited and not synced since (ADR 0029). */
  count: number;
}

/**
 * The way to what waits to be synced, in the top bar, with how much does.
 * Shown only when something does: there is nothing to go to otherwise.
 */
export function SyncLink(props: SyncLinkProps) {
  if (props.count === 0) {
    return null;
  }
  const label =
    props.count === 1 ? "1 edit to sync" : `${props.count} edits to sync`;
  return (
    <Tooltip title={label}>
      <IconButton
        id="sync-link"
        component={Link}
        to="/app/workspace/core/sync"
        size="medium"
        color="inherit"
        aria-label={label}
      >
        <Badge badgeContent={props.count} color="warning" max={99}>
          <SyncIcon />
        </Badge>
      </IconButton>
    </Tooltip>
  );
}

import { Alert, Button } from "@mui/material";
import { Link } from "react-router";

/**
 * On a task of an entity edited since its tasks were made (ADR 0029): the
 * task may not have what the entity has now, until it is synced. Nothing
 * when the entity is in sync, or when there is none.
 */
export function SyncBanner(props: {
  /** What the entity is, as its ids name it: `habit` gives `habit-sync-banner`. */
  kind: string;
  /** What the entity is, as a person would call it. */
  noun: string;
  /** Where the entity's page is. */
  to: (refId: string) => string;
  entity?: {
    ref_id: string;
    name: string;
    sync_pending_since?: string | null;
  } | null;
}) {
  const entity = props.entity;
  if (!entity?.sync_pending_since) {
    return null;
  }
  return (
    <Alert
      id={`${props.kind}-sync-banner`}
      severity="warning"
      variant="outlined"
      sx={{ mb: 1 }}
      action={
        <Button
          component={Link}
          to={props.to(entity.ref_id)}
          size="small"
          color="inherit"
        >
          Go to {props.noun}
        </Button>
      }
    >
      Its {props.noun}, {entity.name}, was edited since this task was made. Sync
      the {props.noun} to bring the task in line with it.
    </Alert>
  );
}

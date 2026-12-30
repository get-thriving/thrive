import { Alert, Button, Typography } from "@mui/material";

import { useTurnOnNotifications } from "#/core/notifications/components/use-turn-on-notifications";
import type { PushOffering } from "#/core/notifications/push-offering";

interface TurnOnNotificationsProps {
  offering: PushOffering;
  /** Called once they are on. */
  onTurnedOn?: () => void;
}

/**
 * The button that turns notifications on for the device the page is open on, or
 * why it can't have them (ADR 0032).
 */
export function TurnOnNotifications(props: TurnOnNotificationsProps) {
  const { canTurnOn, whyNot, problem, busy, turnOn } =
    useTurnOnNotifications(props);

  if (canTurnOn === undefined) {
    return null;
  }
  if (!canTurnOn) {
    return <Typography variant="body2">{whyNot}</Typography>;
  }

  return (
    <>
      {problem && <Alert severity="warning">{problem}</Alert>}
      <Button variant="contained" disabled={busy} onClick={() => void turnOn()}>
        Turn on notifications
      </Button>
    </>
  );
}

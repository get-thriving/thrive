import {
  AppShell,
  type Device,
  type DeviceNotifications as DeviceNotificationsData,
  type NotificationKind,
  PushAnswer,
} from "@jupiter/webapi-client";
import {
  Alert,
  Box,
  Button,
  FormControl,
  FormControlLabel,
  FormHelperText,
  Switch,
  Typography,
} from "@mui/material";
import { useContext } from "react";
import { useFetcher } from "react-router";

import {
  type ActionResult,
  isNoErrorSomeData,
  type SomeErrorNoData,
} from "#/core/infra/action-result";
import { GlobalError } from "#/core/infra/component/errors";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { TurnOnNotifications } from "#/core/notifications/components/turn-on-notifications";
import {
  availableNotificationKinds,
  notificationKindHelp,
  notificationKindName,
} from "#/core/notifications/notification-kinds";

interface DeviceNotificationsProps {
  device: Pick<Device, "app_shell">;
  /** The device's page, whose action takes what is chosen here. */
  action: string;
  /** What the device gets, or undefined if they were never turned on for it. */
  notifications?: DeviceNotificationsData;
  /** Whether it is the one the page is open on. */
  isCurrent: boolean;
  /** What a browser subscribes with. */
  publicKey?: string | null;
  inputsEnabled: boolean;
}

/** Which nudges a device gets, and the way to turn them on for it (ADR 0032). */
export function DeviceNotifications(props: DeviceNotificationsProps) {
  const { notifications, isCurrent, publicKey } = props;
  const isConnected = notifications?.is_connected ?? false;

  return (
    <>
      {!isConnected && !isCurrent && (
        <Typography variant="body2">
          {whyNone(props.device, notifications)}
        </Typography>
      )}
      {!isConnected && isCurrent && publicKey && (
        <Box>
          <TurnOnNotifications publicKey={publicKey} />
        </Box>
      )}
      {notifications && (
        <ChooseKinds
          action={props.action}
          saved={notifications.kinds}
          inputsEnabled={props.inputsEnabled}
        />
      )}
      {notifications && (
        <SendTest action={props.action} isConnected={isConnected} />
      )}
    </>
  );
}

/** Why a device other than this one gets no notifications. */
function whyNone(
  device: Pick<Device, "app_shell">,
  notifications?: DeviceNotificationsData,
): string {
  if (notifications) {
    return "This device gets none for now: you signed out on it, or it stopped taking them. Open Thrive on it to get them again.";
  }
  switch (device.app_shell) {
    case AppShell.BROWSER:
    case AppShell.PWA:
      return "To get notifications on this device, open this page on it and turn them on.";
    default:
      return "The app can't show notifications yet. You can turn them on in a browser.";
  }
}

function ChooseKinds(props: {
  action: string;
  saved: NotificationKind[];
  inputsEnabled: boolean;
}) {
  const row = useInlineRow({
    action: props.action,
    row: "notifications",
    saved: props.saved,
    toFields: (kinds: NotificationKind[]) => ({ kinds: kinds.join(",") }),
  });
  const available = availableNotificationKinds(useContext(TopLevelInfoContext));

  return (
    <InlineRowField id="notifications" label="What to notify you of" row={row}>
      {available.map((kind) => (
        <FormControl key={kind} fullWidth>
          <FormControlLabel
            control={
              <Switch
                disabled={!props.inputsEnabled}
                checked={row.value.includes(kind)}
                onChange={(e) =>
                  // One that is not on show, as its feature is off, stays.
                  row.commit(
                    e.target.checked
                      ? [...row.value, kind]
                      : row.value.filter((it) => it !== kind),
                  )
                }
              />
            }
            label={notificationKindName(kind)}
          />
          <FormHelperText>{notificationKindHelp(kind)}</FormHelperText>
        </FormControl>
      ))}
    </InlineRowField>
  );
}

function SendTest(props: { action: string; isConnected: boolean }) {
  const fetcher = useFetcher<
    ActionResult<{ answer: PushAnswer }> | SomeErrorNoData
  >();
  const answer =
    fetcher.state === "idle" && fetcher.data && isNoErrorSomeData(fetcher.data)
      ? fetcher.data.data.answer
      : undefined;
  // A device that turned out to be gone gets no other test, until it is back.
  const isAnswerOfNow =
    (answer === PushAnswer.DEVICE_GONE) === !props.isConnected;

  return (
    <>
      {props.isConnected && (
        <Box>
          <Button
            variant="outlined"
            disabled={fetcher.state !== "idle"}
            // The panel it is in is a form already, so it can't have its own.
            onClick={() =>
              fetcher.submit(
                { intent: "send-test" },
                { method: "post", action: props.action },
              )
            }
          >
            Send a test
          </Button>
        </Box>
      )}
      <GlobalError actionResult={fetcher.data} />
      {answer && isAnswerOfNow && (
        <Alert severity={answer === PushAnswer.SENT ? "success" : "warning"}>
          {answerText(answer)}
        </Alert>
      )}
    </>
  );
}

function answerText(answer: PushAnswer): string {
  switch (answer) {
    case PushAnswer.SENT:
      return "Sent. It should show up on the device in a moment. If it doesn't, check that the device lets the browser show notifications.";
    case PushAnswer.DEVICE_GONE:
      return "The device no longer takes notifications. Turn them on again from it.";
    case PushAnswer.TRY_AGAIN:
      return "It could not be sent right now. Try again in a while.";
  }
}

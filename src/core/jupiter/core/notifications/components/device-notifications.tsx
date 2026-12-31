import {
  AppShell,
  type Device,
  type DeviceNotifications as DeviceNotificationsData,
  PushAnswer,
} from "@jupiter/webapi-client";
import {
  Alert,
  Box,
  Button,
  FormControlLabel,
  Link as MuiLink,
  Switch,
  Typography,
} from "@mui/material";
import { Link, useFetcher } from "react-router";

import {
  type ActionResult,
  isNoErrorSomeData,
  type SomeErrorNoData,
} from "#/core/infra/action-result";
import { GlobalError } from "#/core/infra/component/errors";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  type InlineRow,
  useInlineRow,
} from "#/core/infra/component/use-inline-row";
import { useTurnOnNotifications } from "#/core/notifications/components/use-turn-on-notifications";
import { isNotified } from "#/core/notifications/is-notified";
import { nativePushChannel } from "#/core/notifications/native-push";
import type { PushOffering } from "#/core/notifications/push-offering";

interface DeviceNotificationsProps {
  device: Pick<Device, "app_shell" | "app_platform">;
  /** The device's page, whose action takes what is chosen here. */
  action: string;
  /** Whether it gets any, or undefined if they were never turned on for it. */
  notifications?: DeviceNotificationsData;
  /** Whether it is the one the page is open on. */
  isCurrent: boolean;
  offering: PushOffering;
  inputsEnabled: boolean;
}

/** Whether a device gets nudges, and the way to change that (ADR 0032). */
export function DeviceNotifications(props: DeviceNotificationsProps) {
  const { notifications } = props;
  const isConnected = notifications?.is_connected ?? false;

  return (
    <>
      {props.isCurrent ? (
        <SwitchThisDevice {...props} />
      ) : (
        <SwitchOtherDevice {...props} />
      )}
      <Typography variant="body2">
        Which ones you get, and when, goes for all of your devices. You choose
        it in{" "}
        <MuiLink component={Link} to="/app/workspace/account">
          your account
        </MuiLink>
        .
      </Typography>
      {notifications?.is_on && (
        <SendTest action={props.action} isConnected={isConnected} />
      )}
    </>
  );
}

/** The device the page is open on, which can say where to send them. */
function SwitchThisDevice(props: DeviceNotificationsProps) {
  const { notifications, offering } = props;
  const isOn = notifications !== undefined && isNotified(notifications);
  const row = useSwitchRow(props.action, isOn);
  const { canTurnOn, whyNot, problem, busy, turnOn } = useTurnOnNotifications({
    offering,
  });

  return (
    <>
      <DeviceSwitch
        row={row}
        disabled={!props.inputsEnabled || busy || (!row.value && !canTurnOn)}
        // Asking the device again, as it may have stopped allowing them.
        onChange={(on) => (on ? void turnOn() : row.commit(false))}
      />
      {problem && <Alert severity="warning">{problem}</Alert>}
      {whyNot && <Typography variant="body2">{whyNot}</Typography>}
    </>
  );
}

/** Another device, which has to have been turned on from there once. */
function SwitchOtherDevice(props: DeviceNotificationsProps) {
  const { notifications, offering } = props;
  const row = useSwitchRow(props.action, notifications?.is_on ?? false);

  return (
    <>
      <DeviceSwitch
        row={row}
        disabled={!props.inputsEnabled || notifications === undefined}
        onChange={row.commit}
      />
      {(notifications === undefined ||
        (notifications.is_on && !notifications.is_connected)) && (
        <Typography variant="body2">
          {whyNone(props.device, offering, notifications)}
        </Typography>
      )}
    </>
  );
}

function useSwitchRow(action: string, saved: boolean): InlineRow<boolean> {
  return useInlineRow({
    action,
    row: "notifications",
    saved,
    toFields: (isOn: boolean) => ({ isOn: String(isOn) }),
  });
}

function DeviceSwitch(props: {
  row: InlineRow<boolean>;
  disabled: boolean;
  onChange: (isOn: boolean) => void;
}) {
  const label = "Notifications on this device";
  return (
    <InlineRowField id="notifications" label={label} row={props.row} compact>
      <FormControlLabel
        control={
          <Switch
            disabled={props.disabled}
            checked={props.row.value}
            onChange={(e) => props.onChange(e.target.checked)}
          />
        }
        label={label}
      />
    </InlineRowField>
  );
}

/** Why a device other than this one gets no notifications. */
function whyNone(
  device: Pick<Device, "app_shell" | "app_platform">,
  offering: PushOffering,
  notifications?: DeviceNotificationsData,
): string {
  if (notifications) {
    return "This device gets none for now: you signed out on it, or it stopped taking them. Open Thrive on it to get them again.";
  }
  return canHaveSome(device, offering)
    ? "To get notifications on this device, turn them on from it first: open this page there."
    : "The app can't show notifications yet. You can turn them on in a browser.";
}

function canHaveSome(
  device: Pick<Device, "app_shell" | "app_platform">,
  offering: PushOffering,
): boolean {
  switch (device.app_shell) {
    case AppShell.BROWSER:
    case AppShell.PWA:
      return true;
    case AppShell.MOBILE_CAPACITOR: {
      const channel = nativePushChannel(device.app_platform);
      return channel !== undefined && offering.channels.includes(channel);
    }
    default:
      return false;
  }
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
      return "Sent. It should show up on the device in a moment. If it doesn't, check that the device lets Thrive, or the browser, show notifications.";
    case PushAnswer.DEVICE_GONE:
      return "The device no longer takes notifications. Turn them on again from it.";
    case PushAnswer.TRY_AGAIN:
      return "It could not be sent right now. Try again in a while.";
  }
}

import {
  NotificationKind,
  type NotificationSettings,
} from "@jupiter/webapi-client";
import {
  Box,
  FormControlLabel,
  FormHelperText,
  OutlinedInput,
  Stack,
  Switch,
} from "@mui/material";
import { useContext } from "react";

import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  availableNotificationKinds,
  notificationKindHelp,
  notificationKindName,
} from "#/core/notifications/notification-kinds";

// Later than this and it could come on the next day. As in Python.
const LATEST_TIME = "23:45";

interface NotificationChoicesProps {
  /** The page whose action takes the rows. */
  action: string;
  settings: NotificationSettings;
  inputsEnabled: boolean;
}

/** Which nudges the user gets, and when, on all of their devices (ADR 0032). */
export function NotificationChoices(props: NotificationChoicesProps) {
  const available = availableNotificationKinds(useContext(TopLevelInfoContext));
  return (
    <Stack
      direction="row"
      spacing={2}
      useFlexGap
      sx={{ flexWrap: "wrap", alignItems: "flex-start" }}
    >
      {available.map((kind) => (
        <Box key={kind} sx={{ flex: "1 1 14rem" }}>
          <NotificationChoice
            action={props.action}
            kind={kind}
            settings={props.settings}
            inputsEnabled={props.inputsEnabled}
          />
        </Box>
      ))}
    </Stack>
  );
}

function NotificationChoice(props: {
  action: string;
  kind: NotificationKind;
  settings: NotificationSettings;
  inputsEnabled: boolean;
}) {
  const { kind, settings } = props;
  const name = notificationKindName(kind);
  const wanted = useInlineRow({
    action: props.action,
    row: kind,
    saved: isWanted(settings, kind),
    toFields: (isOn: boolean) => ({ isOn: String(isOn) }),
  });
  const time = useInlineRow({
    action: props.action,
    row: `${kind}-time`,
    saved: timeOf(settings, kind),
    toFields: (value: string) => ({ time: value }),
    validate: whyNotTime,
  });

  return (
    <>
      <InlineRowField id={kind} label={name} row={wanted} compact>
        <FormControlLabel
          control={
            <Switch
              disabled={!props.inputsEnabled}
              checked={wanted.value}
              onChange={(e) => wanted.commit(e.target.checked)}
            />
          }
          label={name}
        />
        <FormHelperText>{notificationKindHelp(kind)}</FormHelperText>
      </InlineRowField>
      <InlineRowField id={`${kind}-time`} label="Time" row={time}>
        <OutlinedInput
          type="time"
          fullWidth
          inputProps={{ "aria-label": `${name} time` }}
          disabled={!props.inputsEnabled || !wanted.value}
          value={time.value}
          // Typing an hour is a change already, so it is only sent once done.
          onChange={(e) => time.edit(e.target.value)}
          onBlur={() => time.commit()}
        />
      </InlineRowField>
    </>
  );
}

function whyNotTime(time: string): string | null {
  if (time === "") {
    return "It needs a time";
  }
  return time > LATEST_TIME
    ? `It can come at ${LATEST_TIME} at the latest`
    : null;
}

function timeOf(
  settings: NotificationSettings,
  kind: NotificationKind,
): string {
  switch (kind) {
    case NotificationKind.HABITS_OF_THE_DAY:
      return settings.habits_of_the_day_time;
    case NotificationKind.STREAK_LAST_CALL:
      return settings.streak_last_call_time;
  }
}

function isWanted(
  settings: NotificationSettings,
  kind: NotificationKind,
): boolean {
  switch (kind) {
    case NotificationKind.HABITS_OF_THE_DAY:
      return settings.wants_habits_of_the_day;
    case NotificationKind.STREAK_LAST_CALL:
      return settings.wants_streak_last_call;
  }
}

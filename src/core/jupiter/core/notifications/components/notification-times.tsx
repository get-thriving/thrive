import {
  NotificationKind,
  type NotificationSettings,
} from "@jupiter/webapi-client";
import { Box, FormHelperText, OutlinedInput, Stack } from "@mui/material";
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

interface NotificationTimesProps {
  /** The page whose action takes the rows. */
  action: string;
  settings: NotificationSettings;
  inputsEnabled: boolean;
}

/** When in the day each nudge comes, on every device that gets it (ADR 0032). */
export function NotificationTimes(props: NotificationTimesProps) {
  const available = availableNotificationKinds(useContext(TopLevelInfoContext));
  return (
    <Stack
      direction="row"
      spacing={2}
      useFlexGap
      sx={{ flexWrap: "wrap", alignItems: "flex-start" }}
    >
      {available.map((kind) => (
        <Box key={kind} sx={{ flex: "1 1 12rem" }}>
          <NotificationTime
            action={props.action}
            kind={kind}
            saved={timeOf(props.settings, kind)}
            inputsEnabled={props.inputsEnabled}
          />
        </Box>
      ))}
    </Stack>
  );
}

function NotificationTime(props: {
  action: string;
  kind: NotificationKind;
  saved: string;
  inputsEnabled: boolean;
}) {
  const label = notificationKindName(props.kind);
  const row = useInlineRow({
    action: props.action,
    row: `${props.kind}-time`,
    saved: props.saved,
    toFields: (time: string) => ({ time }),
    validate: whyNotTime,
  });

  return (
    <InlineRowField id={`${props.kind}-time`} label={label} row={row}>
      <OutlinedInput
        type="time"
        fullWidth
        inputProps={{ "aria-label": label }}
        disabled={!props.inputsEnabled}
        value={row.value}
        // Typing an hour is a change already, so it is only sent once done.
        onChange={(e) => row.edit(e.target.value)}
        onBlur={() => row.commit()}
      />
      <FormHelperText>{notificationKindHelp(props.kind)}</FormHelperText>
    </InlineRowField>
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

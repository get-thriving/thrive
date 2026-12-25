import { Button, CardContent, Typography, styled } from "@mui/material";
import type { ShouldRevalidateFunction } from "react-router";
import { Duration } from "luxon";
import { useCallback, useContext, useEffect, useState } from "react";
import { isDevelopment } from "@jupiter/core/env";
import { ClientOnly } from "@jupiter/core/infra/component/client-only";
import { makeToolErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { ToolPanel } from "@jupiter/core/infra/component/layout/tool-panel";
import {
  SectionActions,
  ButtonSingle,
} from "@jupiter/core/infra/component/section-actions";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { getPublicName } from "#/core/utils";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";

const DEFAULT_PROD_DURATION = Duration.fromMillis(1000 * 60 * 25);
const DEFAULT_DEV_DURATION = Duration.fromMillis(1000 * 4);
const DEFAULT_STEP_MS = 1000;

export const handle = {
  displayType: DisplayType.TOOL,
  label: "Pomodoro timer",
};

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

// How long an interval is, in whole minutes, or in seconds when it is shorter,
// as the one for development is.
function intervalLength(duration: Duration): string {
  const minutes = Math.floor(duration.as("minutes"));
  if (minutes >= 1) {
    return `${minutes} minute${minutes === 1 ? "" : "s"}`;
  }
  const seconds = Math.round(duration.as("seconds"));
  return `${seconds} second${seconds === 1 ? "" : "s"}`;
}

export default function Pomodoro() {
  const globalProperties = useContext(GlobalPropertiesContext);
  const actualDuration = isDevelopment(globalProperties.env)
    ? DEFAULT_DEV_DURATION
    : DEFAULT_PROD_DURATION;
  const topLevelInfo = useContext(TopLevelInfoContext);
  const [timerValue, setTimerValue] = useState(actualDuration);
  const [timerStarted, setTimerStarted] = useState(false);
  const [timerFinished, setTimerFinished] = useState(false);
  const [intervalHandle, setIntervalHandle] = useState<string | undefined>(
    undefined,
  );

  function startTimer() {
    setTimerStarted(true);
    setTimerFinished(false);
    const newIntervalHandle = setInterval(() => {
      setTimerValue((d) => {
        if (d.toMillis() > 0) {
          return d.minus(DEFAULT_STEP_MS);
        } else {
          return d;
        }
      });
    }, DEFAULT_STEP_MS);
    setIntervalHandle(newIntervalHandle as unknown as string);
  }

  function resetTimer() {
    setTimerStarted(false);
    setTimerFinished(false);
    setTimerValue(actualDuration);

    clearInterval(intervalHandle);
    setIntervalHandle(undefined);
  }

  const notifyToast = useCallback(() => {
    if (!("Notification" in window)) {
      return;
    }

    new Notification(`${getPublicName(globalProperties)} Pomodoro Timer`, {
      icon: "/favicon.ico",
      body: `Your ${intervalLength(actualDuration)} Pomodoro interval is finished!`,
    });
  }, [actualDuration, globalProperties]);

  function notifyAudio() {
    const notificationAudio = new Audio("/pomodoro-notification.mp3");
    notificationAudio.play();
  }

  // A timer still running when the page goes stops with it.
  useEffect(() => {
    return () => clearInterval(intervalHandle);
  }, [intervalHandle]);

  // Once: clearing the interval runs this again, with the timer still at zero.
  useEffect(() => {
    if (timerValue.toMillis() === 0 && !timerFinished) {
      setTimerFinished(true);
      clearInterval(intervalHandle);
      setIntervalHandle(undefined);
      setTimeout(notifyToast, 0);
      setTimeout(notifyAudio, 0);
    }
  }, [timerValue, timerFinished, intervalHandle, notifyToast]);

  return (
    <ToolPanel>
      <SectionCard
        title="Pomodoro Timer"
        actions={
          <SectionActions
            id="pomodoro-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={true}
            actions={[
              ButtonSingle({
                text: "Start",
                highlight: true,
                disabled: timerStarted,
                onClick: () => startTimer(),
              }),
              ButtonSingle({
                text: "Reset",
                disabled: !timerStarted,
                onClick: () => resetTimer(),
              }),
            ]}
          />
        }
      >
        <PomodoroCard finished={timerFinished.toString()}>
          <Typography variant="h2">
            {timerValue.toFormat("mm'm'ss's'")}
          </Typography>
        </PomodoroCard>

        <ClientOnly fallback={<></>}>
          {() => "Notification" in window && <NotificationControl />}
        </ClientOnly>
      </SectionCard>
    </ToolPanel>
  );
}

export const ErrorBoundary = makeToolErrorBoundary(
  () => `There was an error with the pomodoro timing! Please try again!`,
);

interface PomodoroCardProps {
  finished: string;
}

const PomodoroCard = styled(CardContent)<PomodoroCardProps>(
  ({ theme, finished }) => ({
    backgroundColor:
      finished === "true"
        ? theme.palette.info.light
        : theme.palette.background.paper,
  }),
);

function NotificationControl() {
  const [permissionStatus, setPermissionStatus] = useState(
    Notification.permission,
  );

  function enableNotifications() {
    Notification.requestPermission().then((permission) => {
      setPermissionStatus(permission);
    });
  }

  if (permissionStatus === "default") {
    return (
      <Button onClick={enableNotifications} variant="text">
        Enable Notif.
      </Button>
    );
  } else if (permissionStatus === "denied") {
    return (
      <Button variant="text" disabled>
        Notif. Blocked
      </Button>
    );
  } else {
    return (
      <Button variant="text" disabled>
        Notif. Allowed
      </Button>
    );
  }
}

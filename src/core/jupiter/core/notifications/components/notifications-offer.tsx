import { JupiterNotificationsBackend } from "@jupiter/webapi-client";
import {
  Button,
  Card,
  CardActions,
  CardContent,
  Typography,
} from "@mui/material";
import { useCallback, useContext, useEffect, useState } from "react";
import { useFetcher } from "react-router";

import { GlobalPropertiesContext } from "#/core/config-client";
import type { ScoreAction } from "#/core/gamification/scores";
import { streakDays } from "#/core/gamification/streaks";
import { FloatingBox } from "#/core/infra/component/floating-box";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { TurnOnNotifications } from "#/core/notifications/components/turn-on-notifications";
import { pushSupport } from "#/core/notifications/push";
import type { PushOffering } from "#/core/notifications/push-offering";
import { PushSupport } from "#/core/notifications/push-support";

// That they said no, on this device. They can still turn them on themselves.
const DECLINED_KEY = "notifications-offer-declined";

// From here on a streak is worth keeping, and gets a nudge. As in Python.
const STREAK_WORTH_KEEPING = 3;

interface NotificationsOfferProps {
  scoreAction: ScoreAction | undefined;
}

/**
 * Offers notifications when it is clear what they are for: after the first habit
 * of a day, or as a streak gets long enough to keep (ADR 0032). It is once per
 * device, and only where a click is all it takes.
 */
export function NotificationsOffer({ scoreAction }: NotificationsOfferProps) {
  const { notificationsBackend } = useContext(GlobalPropertiesContext);
  const frontDoor = useContext(FrontDoorInfoContext);
  const { load, data } = useFetcher<{
    offering: PushOffering | null;
    canBeOffered: boolean;
  }>();
  const [isReady, setIsReady] = useState(false);
  const [closed, setClosed] = useState(false);
  const isMoment = scoreAction !== undefined && isMomentToOffer(scoreAction);

  useEffect(() => {
    if (
      isMoment &&
      notificationsBackend === JupiterNotificationsBackend.PUSH &&
      !hasDeclined()
    ) {
      void load("/app/workspace/core/notifications/this-device");
    }
  }, [isMoment, load, notificationsBackend]);

  const offering = data?.canBeOffered ? data.offering : null;
  useEffect(() => {
    if (offering) {
      pushSupport(frontDoor, offering)
        .then((support) => setIsReady(support === PushSupport.READY))
        .catch((error: unknown) =>
          console.error("Could not tell if pushes are supported", error),
        );
    }
  }, [frontDoor, offering]);

  const close = useCallback(() => setClosed(true), []);

  if (closed || !isReady || !offering) {
    return null;
  }

  return (
    <FloatingBox>
      <Card role="region" aria-label="Get notifications">
        <CardContent>
          <Typography variant="body1">
            Want a nudge in the evening when habits are left, or when your
            streak is about to end?
          </Typography>
        </CardContent>
        <CardActions sx={{ flexWrap: "wrap", gap: 1 }}>
          <TurnOnNotifications offering={offering} onTurnedOn={close} />
          <Button
            variant="outlined"
            color="secondary"
            onClick={() => {
              decline();
              close();
            }}
          >
            Not now
          </Button>
        </CardActions>
      </Card>
    </FloatingBox>
  );
}

function isMomentToOffer({ streak }: ScoreAction): boolean {
  return (
    streak !== null &&
    (streak.has_new_any_habit_day ||
      (streak.has_new_any_task_day &&
        streakDays(streak.streak_overview.any_task) >= STREAK_WORTH_KEEPING))
  );
}

// A browser can keep a page from storing anything, and then it asks again.
function hasDeclined(): boolean {
  try {
    return window.localStorage.getItem(DECLINED_KEY) !== null;
  } catch {
    return false;
  }
}

function decline(): void {
  try {
    window.localStorage.setItem(DECLINED_KEY, "yes");
  } catch {
    // Then it is only for as long as the page stays open.
  }
}

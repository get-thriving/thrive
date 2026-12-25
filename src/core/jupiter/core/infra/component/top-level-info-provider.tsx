import { PropsWithChildren, useEffect, useState } from "react";
import { DateTime } from "luxon";

import {
  TopLevelInfo,
  TopLevelInfoContext,
} from "#/core/infra/top-level-context";

// How often to look whether the day has turned, in the user's time zone: often
// enough that today moves on right at midnight, and cheap, as the same day
// changes nothing.
const REFRESH_TODAY_MS = 1000;

type TopLevelInfoProviderProps = Omit<TopLevelInfo, "today">;

export function TopLevelInfoProvider(
  props: PropsWithChildren<TopLevelInfoProviderProps>,
) {
  const rightNow = DateTime.local({ zone: props.user.timezone });
  const [today, setToday] = useState(rightNow.toISODate());

  useEffect(() => {
    const timeout = setInterval(() => {
      const rightNow = DateTime.local({ zone: props.user.timezone });
      setToday(rightNow.toISODate());
    }, REFRESH_TODAY_MS);

    return () => {
      clearInterval(timeout);
    };
  }, [props.user.timezone]);

  const topLevelInfo = {
    today,
    userFeatureFlagControls: props.userFeatureFlagControls,
    workspaceFeatureFlagControls: props.workspaceFeatureFlagControls,
    user: props.user,
    userLinkedAuthMethods: props.userLinkedAuthMethods,
    userScoreOverview: props.userScoreOverview,
    access: props.access,
    workspace: props.workspace,
  };

  return (
    <TopLevelInfoContext.Provider value={topLevelInfo}>
      {props.children}
    </TopLevelInfoContext.Provider>
  );
}

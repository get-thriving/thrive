import type { ADate, Initiative } from "@jupiter/webapi-client";
import { Box, Stack } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { initiativeTimePassed } from "#/core/apps/initiatives/time-passed";
import { strataColors } from "#/core/infra/component/strata-tokens";

interface InitiativeTimePassedBarProps {
  initiative: Pick<Initiative, "start_date" | "end_date">;
  today: ADate;
}

/** How long an initiative has been going, and how long it has left. */
export function InitiativeTimePassedBar(props: InitiativeTimePassedBarProps) {
  const time = initiativeTimePassed(props.initiative, props.today);
  return (
    <Stack
      spacing={0.75}
      sx={{ flexGrow: 1, minWidth: "12rem" }}
      data-initiative-time
    >
      <Stack direction="row" sx={{ justifyContent: "space-between" }}>
        <InitiativeMetaText strong>{time.passed}</InitiativeMetaText>
        <InitiativeMetaText>{time.left}</InitiativeMetaText>
      </Stack>
      <Box
        sx={{
          height: 4,
          borderRadius: "2px",
          backgroundColor: strataColors.lineStrong,
        }}
      >
        <Box
          sx={{
            width: `${time.percent}%`,
            height: "100%",
            borderRadius: "2px",
            backgroundColor: strataColors.textMuted,
          }}
        />
      </Box>
    </Stack>
  );
}

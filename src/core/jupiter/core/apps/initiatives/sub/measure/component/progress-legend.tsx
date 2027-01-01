import { Box, Stack } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { strataColors } from "#/core/infra/component/strata-tokens";

/** What the marks on the bars of the outcomes and efforts are. */
export function InitiativeProgressLegend() {
  return (
    <Stack
      direction="row"
      useFlexGap
      sx={{ flexWrap: "wrap", columnGap: 2, rowGap: 0.5, px: 1 }}
    >
      <Stack direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
        <Box
          sx={{
            width: "2px",
            height: "0.75rem",
            backgroundColor: strataColors.text,
          }}
        />
        <InitiativeMetaText>where it should be today</InitiativeMetaText>
      </Stack>
      <Stack direction="row" spacing={0.75} sx={{ alignItems: "center" }}>
        <Stack direction="row" spacing="2px">
          {[0, 1].map((half) => (
            <Box
              key={half}
              sx={{
                width: "0.625rem",
                height: "0.375rem",
                backgroundColor: strataColors.teal,
              }}
            />
          ))}
        </Stack>
        <InitiativeMetaText>a checkpoint</InitiativeMetaText>
      </Stack>
    </Stack>
  );
}

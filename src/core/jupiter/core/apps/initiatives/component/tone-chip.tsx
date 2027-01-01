import { Box } from "@mui/material";

import { initiativeToneColors } from "#/core/apps/initiatives/component/tone";
import type { InitiativeTone } from "#/core/apps/initiatives/standing";
import { strataFonts } from "#/core/infra/component/strata-tokens";

interface InitiativeToneChipProps {
  text: string;
  tone: InitiativeTone;
}

/** A few words on how something is going, in the color of it. */
export function InitiativeToneChip(props: InitiativeToneChipProps) {
  const colors = initiativeToneColors(props.tone);
  return (
    <Box
      component="span"
      data-tone={props.tone}
      sx={{
        display: "inline-block",
        flexShrink: 0,
        px: 0.75,
        borderRadius: "3px",
        fontFamily: strataFonts.mono,
        fontSize: "0.6875rem",
        lineHeight: "1.25rem",
        whiteSpace: "nowrap",
        backgroundColor: colors.chip,
        color: colors.chipText,
      }}
    >
      {props.text}
    </Box>
  );
}

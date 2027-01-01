import { Box } from "@mui/material";
import type { PropsWithChildren } from "react";

import {
  strataColors,
  strataFonts,
} from "#/core/infra/component/strata-tokens";

interface InitiativeMetaTextProps {
  /** As strong as the text around it, for a number that matters. */
  strong?: boolean;
}

/** Small mono text, as dates and counts are written. */
export function InitiativeMetaText(
  props: PropsWithChildren<InitiativeMetaTextProps>,
) {
  return (
    <Box
      component="span"
      sx={{
        fontFamily: strataFonts.mono,
        fontSize: "0.6875rem",
        fontWeight: 400,
        lineHeight: "1rem",
        color: props.strong ? strataColors.text : strataColors.textFaint,
      }}
    >
      {props.children}
    </Box>
  );
}

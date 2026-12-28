import { Box, Stack } from "@mui/material";
import type { PropsWithChildren } from "react";

import { useBigScreen } from "#/core/infra/component/use-big-screen";

interface LifecyclePanelProps {
  /** For a page with little on it, such as a few short fields. */
  narrow?: boolean;
}

export function LifecyclePanel(props: PropsWithChildren<LifecyclePanelProps>) {
  const isBigScreen = useBigScreen();
  return (
    <Box
      sx={{
        paddingTop: "4rem",
        width: !isBigScreen ? "100%" : props.narrow ? "420px" : "600px",
        height: `calc(var(--vh, 1vh) * 100 - env(safe-area-inset-top) - ${
          isBigScreen ? "4rem" : "3.5rem"
        })`,
        overflowY: "scroll",
        paddingLeft: "1rem",
        paddingRight: "1rem",
        alignSelf: "center",
      }}
    >
      <Stack spacing={2}>
        {props.children}
        <Box sx={{ height: "4rem" }}></Box>
      </Stack>
    </Box>
  );
}

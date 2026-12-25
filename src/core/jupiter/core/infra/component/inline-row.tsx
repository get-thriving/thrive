import { Box, Button, FormLabel, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";

import type { InlineRow } from "#/core/infra/component/use-inline-row";

interface InlineRowProps<V> {
  /** The row's name, as its action knows it, for tests and itests to find. */
  id: string;
  label: string;
  row: InlineRow<V>;
  children: ReactNode;
  /** Controls of the row's own, shown next to its state: shortcuts and such. */
  extra?: ReactNode;
}

/**
 * A row of an inline editor (ADR 0029): its label, its controls, and whether
 * what it shows is saved. There is no Save: a row saves when it changes, and
 * says so.
 */
export function InlineRowField<V>(props: InlineRowProps<V>) {
  const { row } = props;
  const labelId = `inline-row-${props.id}-label`;
  return (
    <Box
      role="group"
      aria-labelledby={labelId}
      data-inline-row={props.id}
      data-inline-state={row.state}
      data-inline-saved-count={row.savedCount}
    >
      <Stack
        direction="row"
        spacing={1}
        useFlexGap
        sx={{ minHeight: "1.75rem", alignItems: "center" }}
      >
        <FormLabel id={labelId} sx={{ flexGrow: 1 }}>
          {props.label}
        </FormLabel>
        {props.extra}
        <InlineRowStatus row={row} />
      </Stack>
      {props.children}
      {(row.state === "held" || row.state === "failed") && (
        <Typography
          role="alert"
          variant="caption"
          color="error"
          sx={{ display: "block", mt: 0.5 }}
        >
          {row.state === "held" ? "Not saved: " : "Not saved. "}
          {row.message}
        </Typography>
      )}
    </Box>
  );
}

function InlineRowStatus<V>(props: { row: InlineRow<V> }) {
  const { row } = props;
  switch (row.state) {
    case "saving":
      return (
        <Typography variant="caption" color="text.secondary" aria-live="polite">
          Saving…
        </Typography>
      );
    case "held":
      return (
        <Button size="small" onClick={row.revert}>
          Put back
        </Button>
      );
    case "failed":
      return (
        <>
          <Button size="small" onClick={row.retry}>
            Retry
          </Button>
          <Button size="small" onClick={row.revert}>
            Put back
          </Button>
        </>
      );
    case "saved":
    case "idle":
      return (
        <>
          {row.state === "saved" && (
            <Typography
              variant="caption"
              color="success.main"
              aria-live="polite"
            >
              ✓ Saved
            </Typography>
          )}
          {row.canUndo && (
            <Button size="small" onClick={row.undo} title="Undo this change">
              ↺ Undo
            </Button>
          )}
        </>
      );
  }
}

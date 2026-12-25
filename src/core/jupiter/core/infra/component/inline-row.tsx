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
  /**
   * Only the control, with no line for the label and state: for a toggle that
   * sits next to another row's box, like a todo's key next to its name. The
   * label names it to assistive tech, and a refusal still shows under it.
   */
  compact?: boolean;
}

/**
 * A row of an inline editor (ADR 0029): its label, its controls, and whether
 * what it shows is saved. There is no Save: a row saves when it changes, and
 * says so.
 */
export function InlineRowField<V>(props: InlineRowProps<V>) {
  const { row } = props;
  const labelId = `inline-row-${props.id}-label`;
  if (props.compact) {
    return (
      <Box
        role="group"
        aria-label={props.label}
        data-inline-row={props.id}
        data-inline-state={row.state}
        data-inline-saved-count={row.savedCount}
        sx={{ display: "flex", flexDirection: "column" }}
      >
        {props.children}
        <InlineRowProblem row={row} />
      </Box>
    );
  }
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
      <InlineRowProblem row={row} />
    </Box>
  );
}

function InlineRowProblem<V>(props: { row: InlineRow<V> }) {
  const { row } = props;
  if (row.state !== "held" && row.state !== "failed") {
    return null;
  }
  return (
    <Typography
      role="alert"
      variant="caption"
      color="error"
      sx={{ display: "block", mt: 0.5 }}
    >
      {row.state === "held" ? "Not saved: " : "Not saved. "}
      {row.message}
    </Typography>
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

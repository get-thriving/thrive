import { OutlinedInput } from "@mui/material";

import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";

interface InlineTextRowProps {
  /** The page whose action takes the row. */
  action: string;
  /** Which row this is, as the action knows it. */
  row: string;
  /** The form field the text goes in. */
  field: string;
  label: string;
  saved: string;
  inputsEnabled: boolean;
  /** Why the text would be refused, or null when it may be sent. */
  validate?: (value: string) => string | null;
  /** The id of the box, for a label or a test to find it. */
  inputId?: string;
  multiline?: boolean;
}

/**
 * A row of an inline editor (ADR 0029) that is one text box: it saves on
 * Enter (a new line, in a box of several) and when it loses the focus.
 */
export function InlineTextRow(props: InlineTextRowProps) {
  const row = useInlineRow({
    action: props.action,
    row: props.row,
    saved: props.saved,
    toFields: (value: string) => ({ [props.field]: value }),
    validate: props.validate,
  });

  return (
    <InlineRowField id={props.row} label={props.label} row={row}>
      <OutlinedInput
        id={props.inputId ?? `${props.field}-input`}
        name={props.field}
        inputProps={{ "aria-label": props.label }}
        fullWidth
        multiline={props.multiline}
        disabled={!props.inputsEnabled}
        value={row.value}
        onChange={(e) => row.edit(e.target.value)}
        onBlur={() => row.commit()}
        onKeyDown={(e) => {
          if (e.key === "Enter" && !props.multiline) {
            e.preventDefault();
            row.commit();
          }
        }}
      />
    </InlineRowField>
  );
}

/** Refuses an empty text, saying what it is for. */
export function needsText(what: string): (value: string) => string | null {
  return (value) => (value.trim() === "" ? what : null);
}

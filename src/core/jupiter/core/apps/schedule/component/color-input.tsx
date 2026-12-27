import { ScheduleStreamColor } from "@jupiter/webapi-client";
import { Box, MenuItem, Select } from "@mui/material";

import { scheduleStreamColorName } from "#/core/apps/schedule/sub/stream/color";
import { ScheduleStreamColorTag } from "#/core/apps/schedule/component/color-tag";

interface ScheduleStreamColorInputProps {
  labelId: string;
  /** The label in the outline; none when a row's label names it. */
  label?: string;
  name: string;
  readOnly: boolean;
  /** The color shown first, or always, when there is an `onChange`. */
  value: ScheduleStreamColor;
  /** Makes the input controlled: a color picked goes here. */
  onChange?: (value: ScheduleStreamColor) => void;
}

export function ScheduleStreamColorInput(props: ScheduleStreamColorInputProps) {
  const { onChange } = props;
  return (
    <Select
      labelId={props.labelId}
      label={props.label}
      name={props.name}
      readOnly={props.readOnly}
      disabled={props.readOnly}
      defaultValue={onChange === undefined ? props.value : undefined}
      value={onChange === undefined ? undefined : props.value}
      onChange={
        onChange === undefined
          ? undefined
          : (e) => onChange(e.target.value as ScheduleStreamColor)
      }
    >
      {Object.values(ScheduleStreamColor).map((st) => (
        <MenuItem key={st} value={st}>
          <Box sx={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <ScheduleStreamColorTag color={st} />
            {scheduleStreamColorName(st)}
          </Box>
        </MenuItem>
      ))}
    </Select>
  );
}

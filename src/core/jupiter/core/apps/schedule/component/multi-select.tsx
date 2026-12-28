import type { ScheduleStreamSummary } from "@jupiter/webapi-client";
import { Box, Chip, MenuItem, Select } from "@mui/material";

import { ScheduleStreamColorTag } from "#/core/apps/schedule/component/color-tag";

interface ScheduleStreamMultiSelectProps {
  labelId: string;
  /** The label in the outline; none when a row's label names it. */
  label?: string;
  name: string;
  readOnly: boolean;
  allScheduleStreams: Array<ScheduleStreamSummary>;
  /** The streams picked first, or always, when there is an `onChange`. */
  defaultValue?: Array<string>;
  /** Makes the input controlled: the streams picked go here. */
  onChange?: (refIds: Array<string>) => void;
}

export function ScheduleStreamMultiSelect(
  props: ScheduleStreamMultiSelectProps,
) {
  const { onChange } = props;
  const picked = props.defaultValue ?? [];
  const allScheduleStreamsByRefId = new Map(
    props.allScheduleStreams.map((st) => [st.ref_id, st]),
  );
  return (
    <Select
      labelId={props.labelId}
      label={props.label}
      name={props.name}
      readOnly={props.readOnly}
      disabled={props.readOnly}
      multiple
      defaultValue={onChange === undefined ? picked : undefined}
      value={onChange === undefined ? undefined : picked}
      onChange={
        onChange === undefined
          ? undefined
          : (e) =>
              onChange(
                typeof e.target.value === "string"
                  ? e.target.value.split(",")
                  : e.target.value,
              )
      }
      renderValue={(selected) => (
        <Box sx={{ display: "flex", flexWrap: "wrap", gap: 0.5 }}>
          {selected.map((value) => (
            <Chip
              key={value}
              label={
                allScheduleStreamsByRefId.get(value)?.name ?? "Unknown stream"
              }
            />
          ))}
        </Box>
      )}
    >
      {props.allScheduleStreams.map((st) => (
        <MenuItem key={st.ref_id} value={st.ref_id}>
          <Box sx={{ display: "flex", alignItems: "center", gap: "0.25rem" }}>
            {st.name}
            <ScheduleStreamColorTag color={st.color} />
          </Box>
        </MenuItem>
      ))}
    </Select>
  );
}

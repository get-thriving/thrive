import { FormControl, InputLabel, OutlinedInput } from "@mui/material";

/** A labelled value to read, which is not for changing. */
export function ReadOnlyField(props: {
  id: string;
  label: string;
  value: string;
}) {
  return (
    <FormControl fullWidth>
      <InputLabel id={`${props.id}-label`} htmlFor={props.id} shrink>
        {props.label}
      </InputLabel>
      <OutlinedInput
        id={props.id}
        label={props.label}
        notched
        readOnly
        disabled
        value={props.value}
      />
    </FormControl>
  );
}

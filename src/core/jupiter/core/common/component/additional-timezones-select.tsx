import type { Timezone } from "@jupiter/webapi-client";
import { Autocomplete, TextField } from "@mui/material";

interface AdditionalTimezonesSelectProps {
  id: string;
  label: string;
  value: Array<Timezone>;
  onChange: (value: Array<Timezone>) => void;
  maxTimezones: number;
  inputsEnabled: boolean;
}

/** Picks the extra time zones, up to as many as are allowed. */
export function AdditionalTimezonesSelect(
  props: AdditionalTimezonesSelectProps,
) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const allTimezonesAsOptions = (Intl as any).supportedValuesOf(
    "timeZone",
  ) as Array<string>;

  return (
    <Autocomplete
      id={props.id}
      multiple
      options={allTimezonesAsOptions}
      readOnly={!props.inputsEnabled}
      value={props.value as Array<string>}
      onChange={(event, newValues) =>
        props.onChange(
          newValues.slice(0, props.maxTimezones) as Array<Timezone>,
        )
      }
      getOptionDisabled={() => props.value.length >= props.maxTimezones}
      renderInput={(params) => (
        <TextField {...params} autoComplete="off" label={props.label} />
      )}
    />
  );
}

import { Autocomplete, TextField } from "@mui/material";
import { useEffect, useState } from "react";

import { autocompleteSingleLineSx } from "#/core/common/component/autocomplete";

interface TimezoneSelectProps {
  id: string;
  name: string;
  initialValue?: string;
  inputsEnabled: boolean;
}

export function TimezoneSelect(props: TimezoneSelectProps) {
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const allTimezonesAsOptions = (Intl as any).supportedValuesOf("timeZone");

  const [realValue, setRealValue] = useState(
    props.initialValue || "Europe/London",
  );
  // The browser's time zone is a guess for someone who has none yet: a time
  // zone already chosen stays, or saving the form would move it to wherever
  // the browser happens to be.
  useEffect(() => {
    if (!props.initialValue) {
      setRealValue(Intl.DateTimeFormat().resolvedOptions().timeZone);
    }
  }, [props.initialValue]);

  return (
    <Autocomplete
      id={props.id}
      options={allTimezonesAsOptions}
      readOnly={!props.inputsEnabled}
      sx={autocompleteSingleLineSx}
      value={realValue}
      onChange={(event, newValue) => setRealValue(newValue)}
      disableClearable={true}
      renderInput={(params) => (
        <TextField
          {...params}
          name={props.name}
          autoComplete="off"
          label="Your Timezone"
        />
      )}
    />
  );
}

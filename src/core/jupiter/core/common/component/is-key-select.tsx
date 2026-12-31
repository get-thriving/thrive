import { ToggleButton } from "@mui/material";
import { Key as KeyIcon } from "@mui/icons-material";
import { useEffect, useState } from "react";

interface IsKeySelectProps {
  name: string;
  value?: boolean;
  inputsEnabled: boolean;
  defaultValue?: boolean;
  onChange?: (value: boolean) => void;
}

export function IsKeySelect(props: IsKeySelectProps) {
  const [value, setValue] = useState(
    props.value ?? props.defaultValue ?? false,
  );
  useEffect(() => {
    setValue(props.value ?? props.defaultValue ?? false);
  }, [props.value, props.defaultValue]);

  return (
    <>
      <ToggleButton
        value={props.name}
        aria-label="Key"
        title="Key"
        selected={value}
        disabled={!props.inputsEnabled}
        onChange={() => {
          setValue(!value);
          props.onChange?.(!value);
        }}
        sx={{ height: "100%", minWidth: "2rem" }}
      >
        <KeyIcon />
      </ToggleButton>
      {value && <input type="hidden" name={props.name} value={"on"} />}
    </>
  );
}

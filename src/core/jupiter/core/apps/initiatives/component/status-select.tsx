import { InitiativeStatus } from "@jupiter/webapi-client";
import { ToggleButton, ToggleButtonGroup } from "@mui/material";

import { initiativeStatusName } from "#/core/apps/initiatives/status";

interface InitiativeStatusSelectProps {
  value: InitiativeStatus;
  inputsEnabled: boolean;
  onChange: (status: InitiativeStatus) => void;
}

export function InitiativeStatusSelect(props: InitiativeStatusSelectProps) {
  return (
    <ToggleButtonGroup
      value={props.value}
      exclusive
      fullWidth
      size="small"
      aria-label="Status"
      disabled={!props.inputsEnabled}
      onChange={(_, status: InitiativeStatus | null) => {
        if (status !== null) {
          props.onChange(status);
        }
      }}
    >
      {Object.values(InitiativeStatus).map((status) => (
        <ToggleButton key={status} value={status}>
          {initiativeStatusName(status)}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}

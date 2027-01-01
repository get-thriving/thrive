import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { ToggleButton, ToggleButtonGroup } from "@mui/material";

import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";

interface InitiativeMeasureRoleSelectProps {
  value: InitiativeMeasureRole;
  inputsEnabled: boolean;
  onChange: (role: InitiativeMeasureRole) => void;
}

export function InitiativeMeasureRoleSelect(
  props: InitiativeMeasureRoleSelectProps,
) {
  return (
    <ToggleButtonGroup
      value={props.value}
      exclusive
      fullWidth
      size="small"
      aria-label="Counts as"
      disabled={!props.inputsEnabled}
      onChange={(_, role: InitiativeMeasureRole | null) => {
        if (role !== null) {
          props.onChange(role);
        }
      }}
    >
      {Object.values(InitiativeMeasureRole).map((role) => (
        <ToggleButton key={role} value={role}>
          {initiativeMeasureRoleName(role)}
        </ToggleButton>
      ))}
    </ToggleButtonGroup>
  );
}

import { TimePlanActivityKind } from "@jupiter/webapi-client";
import { ToggleButton, ToggleButtonGroup } from "@mui/material";
import { useEffect, useState } from "react";

import { timePlanActivityKindName } from "#/core/apps/time_plans/sub/activity/kind";

interface TimePlanActivityKindSelectProps {
  /** The id of the label that names it. */
  labelId?: string;
  name: string;
  defaultValue: TimePlanActivityKind;
  inputsEnabled: boolean;
  onChange?: (kind: TimePlanActivityKind) => void;
}

export function TimePlanActivitKindSelect(
  props: TimePlanActivityKindSelectProps,
) {
  const [kind, setKind] = useState<TimePlanActivityKind>(props.defaultValue);

  useEffect(() => {
    setKind(props.defaultValue);
  }, [props.defaultValue]);

  return (
    <>
      <ToggleButtonGroup
        aria-labelledby={props.labelId}
        size="small"
        fullWidth
        value={kind}
        exclusive
        onChange={(_, newKind) => {
          if (newKind === null) {
            return;
          }
          setKind(newKind);
          props.onChange?.(newKind);
        }}
        sx={{ height: "100%" }}
      >
        <ToggleButton
          id="time-plan-activity-kind-finish"
          disabled={!props.inputsEnabled}
          value={TimePlanActivityKind.FINISH}
        >
          {timePlanActivityKindName(TimePlanActivityKind.FINISH)}
        </ToggleButton>
        <ToggleButton
          id="time-plan-activity-kind-make-progress"
          disabled={!props.inputsEnabled}
          value={TimePlanActivityKind.MAKE_PROGRESS}
        >
          {timePlanActivityKindName(TimePlanActivityKind.MAKE_PROGRESS)}
        </ToggleButton>
      </ToggleButtonGroup>
      <input name={props.name} type="hidden" value={kind} />
    </>
  );
}

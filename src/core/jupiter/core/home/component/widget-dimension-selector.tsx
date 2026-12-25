import { MenuItem, Select, Typography } from "@mui/material";
import {
  HomeTabTarget,
  WidgetDimension,
  WidgetType,
  WidgetTypeConstraints,
} from "@jupiter/webapi-client";
import { useEffect, useState } from "react";

import { widgetDimensionName } from "#/core/home/sub/widget/root";

interface WidgetDimensionSelectorProps {
  /** The id of the label that names it. */
  labelId?: string;
  name: string;
  value?: WidgetDimension;
  defaultValue?: WidgetDimension;
  onChange?: (dimension: WidgetDimension) => void;
  inputsEnabled?: boolean;
  target: HomeTabTarget;
  widgetType: WidgetType;
  widgetConstraints: Record<string, WidgetTypeConstraints>;
}

export function WidgetDimensionSelector(props: WidgetDimensionSelectorProps) {
  const constraintForType = props.widgetConstraints[props.widgetType];
  // The dimensions are by target, and the first one the target allows is
  // the one a new widget gets.
  const firstAllowedDimension =
    constraintForType?.allowed_dimensions[props.target]?.[0];
  const [theDimension, setTheDimension] = useState(
    props.value || props.defaultValue || firstAllowedDimension,
  );

  useEffect(() => {
    setTheDimension(props.value || props.defaultValue || firstAllowedDimension);
  }, [props.value, props.defaultValue, firstAllowedDimension]);

  if (!constraintForType) {
    return <Typography>No constraints for this widget type</Typography>;
  }

  if (Object.keys(constraintForType.allowed_dimensions).length === 0) {
    return <Typography>No dimensions allowed for this widget type</Typography>;
  }

  const constraintForTarget =
    constraintForType.allowed_dimensions[props.target];

  if (!constraintForTarget) {
    return <Typography>No dimensions allowed for this widget type</Typography>;
  }

  return (
    <>
      <Select
        labelId={props.labelId}
        name={props.name}
        value={theDimension}
        disabled={!props.inputsEnabled}
        fullWidth
        onChange={(event) => {
          setTheDimension(event.target.value as WidgetDimension);
          props.onChange?.(event.target.value as WidgetDimension);
        }}
      >
        {constraintForTarget.map((dimension) => (
          <MenuItem key={dimension} value={dimension}>
            {widgetDimensionName(dimension as WidgetDimension)}
          </MenuItem>
        ))}
      </Select>
    </>
  );
}

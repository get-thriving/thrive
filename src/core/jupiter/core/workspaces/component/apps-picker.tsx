import type { WorkspaceFeatureFlagsControls } from "@jupiter/webapi-client";
import { FeatureControl } from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { featureControlImpliesReadonly } from "#/core/features";
import { RAIL_ENTRIES } from "#/core/infra/component/shell/rail-entries";
import { strataColors } from "#/core/infra/component/strata-tokens";

interface WorkspaceAppsPickerProps {
  name: string;
  inputsEnabled: boolean;
  featureFlagsControls: WorkspaceFeatureFlagsControls;
  defaultFeatureFlags: Record<string, boolean>;
}

/**
 * A grid of the apps of a workspace, each with the name and the icon it has in
 * the rail, to pick the ones to start with. It posts the workspace features
 * behind the apps picked. The apps nobody can turn on here are left out.
 */
export function WorkspaceAppsPicker(props: WorkspaceAppsPickerProps) {
  const apps = RAIL_ENTRIES.flatMap((entry) =>
    (entry.features ?? []).map((feature) => ({
      feature,
      label: entry.label,
      Icon: entry.icon,
      control: props.featureFlagsControls.controls[feature],
    })),
  ).filter(
    ({ control }) =>
      control === FeatureControl.USER || control === FeatureControl.ALWAYS_ON,
  );

  return (
    <Box
      role="group"
      aria-label="Apps"
      sx={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fill, minmax(6.5rem, 1fr))",
        gap: 1,
      }}
    >
      {apps.map(({ feature, label, Icon, control }) => {
        const enabled =
          props.inputsEnabled && !featureControlImpliesReadonly(control);
        return (
          <Box
            key={feature}
            component="label"
            sx={{
              position: "relative",
              cursor: enabled ? "pointer" : "default",
            }}
          >
            <Box
              component="input"
              type="checkbox"
              name={props.name}
              value={feature}
              disabled={!enabled}
              defaultChecked={props.defaultFeatureFlags[feature]}
              sx={{
                // Over the whole tile, but not seen: the tile shows its state.
                position: "absolute",
                inset: 0,
                width: "100%",
                height: "100%",
                margin: 0,
                opacity: 0,
                cursor: "inherit",
              }}
            />
            {/* A disabled box posts nothing, and this app is always on. */}
            {control === FeatureControl.ALWAYS_ON && (
              <input type="hidden" name={props.name} value={feature} />
            )}
            <Box
              sx={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                justifyContent: "center",
                gap: 0.75,
                height: "5.5rem",
                px: 0.5,
                textAlign: "center",
                border: `1px solid ${strataColors.lineStrong}`,
                borderRadius: 1,
                color: strataColors.textMuted,
                "input:hover:enabled ~ &": {
                  borderColor: strataColors.textFaint,
                },
                "input:checked ~ &": {
                  borderColor: strataColors.amber,
                  backgroundColor: strataColors.amberTint,
                  color: strataColors.text,
                },
                "input:checked ~ & svg": { color: strataColors.amber },
                "input:focus-visible ~ &": {
                  outline: `2px solid ${strataColors.amber}`,
                  outlineOffset: 2,
                },
              }}
            >
              <Icon />
              <span>{label}</span>
            </Box>
          </Box>
        );
      })}
    </Box>
  );
}

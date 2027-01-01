import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { initiativeToneColors } from "#/core/apps/initiatives/component/tone";
import { checkpointMarks } from "#/core/apps/initiatives/sub/measure/checkpoint-marks";
import { initiativeProgressStateTone } from "#/core/apps/initiatives/sub/measure/progress-state";
import { strataColors } from "#/core/infra/component/strata-tokens";

interface InitiativeProgressBarProps {
  entry: InitiativeMeasureEntry;
  label: string;
}

/**
 * How far an outcome or an effort is, with a tick where it should be today and a gap
 * at each checkpoint.
 */
export function InitiativeProgressBar(props: InitiativeProgressBarProps) {
  const { progress } = props.entry;
  const percent = progress?.percent ?? 0;
  const expected = progress?.expected_percent;
  return (
    <Box
      role="progressbar"
      aria-label={props.label}
      aria-valuemin={0}
      aria-valuemax={100}
      aria-valuenow={Math.round(percent)}
      sx={{ position: "relative", height: "0.75rem" }}
    >
      <Box
        sx={{
          position: "absolute",
          inset: "0.1875rem 0",
          overflow: "hidden",
          borderRadius: "3px",
          backgroundColor: strataColors.lineStrong,
        }}
      >
        <Box
          sx={{
            height: "100%",
            width: `${percent}%`,
            backgroundColor: progress
              ? initiativeToneColors(
                  initiativeProgressStateTone(progress.state),
                ).bar
              : "transparent",
          }}
        />
      </Box>
      {checkpointMarks(props.entry).map((mark) => (
        <Box
          key={mark}
          data-checkpoint-mark
          sx={{
            position: "absolute",
            insetBlock: "0.1875rem",
            left: `${mark}%`,
            width: "2px",
            backgroundColor: strataColors.ground,
          }}
        />
      ))}
      {expected !== null && expected !== undefined && (
        <Box
          data-expected-tick
          title="Where it should be today"
          sx={{
            position: "absolute",
            insetBlock: 0,
            left: `min(${expected}%, calc(100% - 2px))`,
            width: "2px",
            backgroundColor: strataColors.text,
          }}
        />
      )}
    </Box>
  );
}

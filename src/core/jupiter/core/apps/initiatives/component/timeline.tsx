import type { ADate } from "@jupiter/webapi-client";
import { Box } from "@mui/material";
import type { PropsWithChildren } from "react";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import type { InitiativeTimeline } from "#/core/apps/initiatives/timeline";
import { initiativeTimelinePosition } from "#/core/apps/initiatives/timeline";
import { strataColors } from "#/core/infra/component/strata-tokens";

interface InitiativeTimelineScaleProps {
  timeline: InitiativeTimeline;
  today: ADate;
}

/** The quarters over the bars, and where today is. */
export function InitiativeTimelineScale(props: InitiativeTimelineScaleProps) {
  const now = initiativeTimelinePosition(props.timeline, props.today);
  return (
    // As far in as the bars are, which are within the padding of a card.
    <Box data-initiative-scale sx={{ px: "17px" }}>
      <Box sx={{ position: "relative", height: "2.25rem" }}>
        {props.timeline.quarters.map((quarter) => (
          <At key={quarter.name + quarter.at} part={quarter.at} top={0}>
            <InitiativeMetaText>{quarter.name}</InitiativeMetaText>
          </At>
        ))}
        <At part={Math.min(now, 0.9)} top="1.125rem">
          <InitiativeMetaText strong>today</InitiativeMetaText>
        </At>
      </Box>
    </Box>
  );
}

function At(props: PropsWithChildren<{ part: number; top: number | string }>) {
  return (
    <Box
      sx={{
        position: "absolute",
        left: `${props.part * 100}%`,
        top: props.top,
        whiteSpace: "nowrap",
      }}
    >
      {props.children}
    </Box>
  );
}

interface InitiativeTimelineBarProps {
  left: number;
  width: number;
  now: number;
  color: string;
}

/** When an initiative is, on the scale, with a tick for today. */
export function InitiativeTimelineBar(props: InitiativeTimelineBarProps) {
  return (
    <Box aria-hidden sx={{ position: "relative", height: "1rem" }}>
      <Box
        sx={{
          position: "absolute",
          top: "0.25rem",
          left: `${props.left * 100}%`,
          width: `${props.width * 100}%`,
          minWidth: 4,
          height: "0.5rem",
          borderRadius: "3px",
          backgroundColor: props.color,
        }}
      />
      <Box
        sx={{
          position: "absolute",
          top: 0,
          bottom: 0,
          left: `${props.now * 100}%`,
          width: "2px",
          backgroundColor: strataColors.text,
        }}
      />
    </Box>
  );
}

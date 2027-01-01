import type { InitiativeFindResultEntry } from "@jupiter/webapi-client";
import { InitiativeStatus } from "@jupiter/webapi-client";
import { Box, Link as MuiLink, Stack } from "@mui/material";
import { useState } from "react";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { initiativeStanding } from "#/core/apps/initiatives/standing";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { countSummary } from "#/core/infra/component/count-summary";
import { EntityLink } from "#/core/infra/component/entity-card";

interface InitiativeLifePlanListProps {
  entries: InitiativeFindResultEntry[];
}

/**
 * The initiatives of a goal or an aspect, in the life plan. A life is too long for a
 * bar to say when one of them is, so that is in words. The finished ones are only
 * counted until they are asked for.
 */
export function InitiativeLifePlanList(props: InitiativeLifePlanListProps) {
  const [showFinished, setShowFinished] = useState(false);
  const isFinished = ({ initiative }: InitiativeFindResultEntry) =>
    initiative.status === InitiativeStatus.FINISHED;
  const finished = props.entries.filter(isFinished);
  return (
    <Stack spacing={0.5} useFlexGap sx={{ alignItems: "flex-start" }}>
      {props.entries
        .filter((entry) => !isFinished(entry))
        .map((entry) => (
          <InitiativeLine key={entry.initiative.ref_id} entry={entry} />
        ))}
      {finished.length > 0 && (
        <MuiLink
          component="button"
          type="button"
          variant="caption"
          aria-expanded={showFinished}
          onClick={() => setShowFinished(!showFinished)}
        >
          {countSummary(
            finished.length,
            "finished initiative",
            "finished initiatives",
          )}
        </MuiLink>
      )}
      {showFinished &&
        finished.map((entry) => (
          <InitiativeLine key={entry.initiative.ref_id} entry={entry} />
        ))}
    </Stack>
  );
}

function InitiativeLine(props: { entry: InitiativeFindResultEntry }) {
  const { initiative, measures } = props.entry;
  return (
    <EntityLink
      inline
      to={`/app/workspace/apps/initiatives/${initiative.ref_id}`}
    >
      <Box
        sx={{
          display: "flex",
          flexWrap: "wrap",
          alignItems: "center",
          columnGap: 1,
          minWidth: 0,
        }}
      >
        <EntityNameComponent name={`🧭 ${initiative.name}`} />
        <InitiativeMetaText>
          {initiativeDatesName(initiative.start_date, initiative.end_date)}
        </InitiativeMetaText>
        <InitiativeToneChip
          {...initiativeStanding(initiative, measures ?? [])}
        />
      </Box>
    </EntityLink>
  );
}

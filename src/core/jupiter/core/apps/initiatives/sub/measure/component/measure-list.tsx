import type { ADate, InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { Box, Stack } from "@mui/material";

import { InitiativeCheckpoints } from "#/core/apps/initiatives/sub/measure/component/checkpoints";
import { InitiativeMeasureRow } from "#/core/apps/initiatives/sub/measure/component/measure-row";
import type { InitiativeRange } from "#/core/apps/initiatives/sub/measure/target-draft";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";

interface InitiativeMeasureListProps {
  initiativeRefId: string;
  range: InitiativeRange;
  entries: InitiativeMeasureEntry[];
  today: ADate;
  /** For where there is only room for how each is going. */
  withoutCheckpoints?: boolean;
}

/** The outcomes or the efforts of an initiative, and how each is going. */
export function InitiativeMeasureList(props: InitiativeMeasureListProps) {
  return (
    <Box sx={{ containerType: "inline-size" }}>
      <EntityStack>
        {props.entries.map((entry) => (
          <EntityCard
            key={`initiative-measure-${entry.measure.ref_id}`}
            entityId={`initiative-measure-${entry.measure.ref_id}`}
          >
            <Stack sx={{ width: "100%" }}>
              <EntityLink
                to={`/app/workspace/apps/initiatives/${props.initiativeRefId}/measures/${entry.measure.ref_id}`}
              >
                <InitiativeMeasureRow
                  entry={entry}
                  range={props.range}
                  today={props.today}
                />
              </EntityLink>
              {!props.withoutCheckpoints && (
                <InitiativeCheckpoints
                  entry={entry}
                  range={props.range}
                  today={props.today}
                />
              )}
            </Stack>
          </EntityCard>
        ))}
      </EntityStack>
    </Box>
  );
}

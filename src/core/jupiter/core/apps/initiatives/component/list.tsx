import type { ADate, InitiativeFindResultEntry } from "@jupiter/webapi-client";
import { Box, Stack } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeTimelineBar } from "#/core/apps/initiatives/component/timeline";
import { initiativeToneColors } from "#/core/apps/initiatives/component/tone";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { initiativeStanding } from "#/core/apps/initiatives/standing";
import type { InitiativeTimeline } from "#/core/apps/initiatives/timeline";
import {
  initiativeTimelineBar,
  initiativeTimelinePosition,
} from "#/core/apps/initiatives/timeline";
import { EntityNameOneLineComponent } from "#/core/common/component/entity-name";
import { IsKeyTag } from "#/core/common/component/is-key-tag";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";

interface InitiativeListProps {
  entries: InitiativeFindResultEntry[];
  today: ADate;
  /** The scale to put each of them on. Without it there are no bars. */
  timeline?: InitiativeTimeline;
}

/** Initiatives with when they are and how they are going. */
export function InitiativeList(props: InitiativeListProps) {
  const { timeline } = props;
  return (
    <EntityStack>
      {props.entries.map(({ initiative, measures }) => {
        const standing = initiativeStanding(initiative, measures ?? []);
        return (
          <EntityCard
            key={`initiative-${initiative.ref_id}`}
            entityId={`initiative-${initiative.ref_id}`}
          >
            <EntityLink
              to={`/app/workspace/apps/initiatives/${initiative.ref_id}`}
            >
              <Box sx={{ width: "100%", minWidth: 0 }}>
                <Stack
                  direction="row"
                  spacing={1}
                  useFlexGap
                  sx={{ alignItems: "center", minWidth: 0 }}
                >
                  <IsKeyTag isKey={initiative.is_key} />
                  <Stack
                    direction="row"
                    useFlexGap
                    sx={{
                      flexGrow: 1,
                      minWidth: 0,
                      flexWrap: "wrap",
                      columnGap: 1,
                      alignItems: "baseline",
                    }}
                  >
                    <EntityNameOneLineComponent name={initiative.name} />
                    <InitiativeMetaText>
                      {initiativeDatesName(
                        initiative.start_date,
                        initiative.end_date,
                      )}
                    </InitiativeMetaText>
                  </Stack>
                  <InitiativeToneChip {...standing} />
                </Stack>
                {timeline !== undefined && (
                  <InitiativeTimelineBar
                    {...initiativeTimelineBar(timeline, initiative)}
                    now={initiativeTimelinePosition(timeline, props.today)}
                    color={initiativeToneColors(standing.tone).bar}
                  />
                )}
              </Box>
            </EntityLink>
          </EntityCard>
        );
      })}
    </EntityStack>
  );
}

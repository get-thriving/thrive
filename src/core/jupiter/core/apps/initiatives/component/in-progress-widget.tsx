import type {
  ADate,
  InitiativeFindResultEntry,
  InitiativeMeasureEntry,
} from "@jupiter/webapi-client";
import { DocsHelpSubject, InitiativeMeasureRole } from "@jupiter/webapi-client";
import { Box, Stack } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeStateBlocks } from "#/core/apps/initiatives/component/state-blocks";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeStanding } from "#/core/apps/initiatives/standing";
import { initiativeTimePassed } from "#/core/apps/initiatives/time-passed";
import { EntityNameOneLineComponent } from "#/core/common/component/entity-name";
import { IsKeyTag } from "#/core/common/component/is-key-tag";
import type { WidgetProps } from "#/core/home/component/common";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityNoNothingCard } from "#/core/infra/component/entity-no-nothing-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { StandardDivider } from "#/core/infra/component/standard-divider";

/** The initiatives in progress, the key ones first, at a glance. */
export function InitiativesInProgressWidget(props: WidgetProps) {
  const entries = sortInitiativesNaturally(props.initiatives!.inProgress);
  if (entries.length === 0) {
    return (
      <EntityNoNothingCard
        title="No Initiatives In Progress"
        message="There are no initiatives in progress. You can start one, or create a new one."
        newEntityLocations="/app/workspace/apps/initiatives/new"
        helpSubject={DocsHelpSubject.INITIATIVES}
      />
    );
  }
  return (
    <>
      <StandardDivider title="🧭 Initiatives In Progress" size="large" />
      <EntityStack>
        {[
          ...entries.filter(({ initiative }) => initiative.is_key),
          ...entries.filter(({ initiative }) => !initiative.is_key),
        ].map((entry) => (
          <InitiativeGlance
            key={entry.initiative.ref_id}
            entry={entry}
            today={props.topLevelInfo.today}
          />
        ))}
      </EntityStack>
    </>
  );
}

function InitiativeGlance(props: {
  entry: InitiativeFindResultEntry;
  today: ADate;
}) {
  const { initiative } = props.entry;
  const measures = props.entry.measures as InitiativeMeasureEntry[];
  const dates = initiativeDatesName(initiative.start_date, initiative.end_date);
  return (
    <EntityCard entityId={`initiative-glance-${initiative.ref_id}`}>
      <EntityLink to={`/app/workspace/apps/initiatives/${initiative.ref_id}`}>
        <Stack spacing={0.5} sx={{ width: "100%", minWidth: 0 }}>
          <Stack
            direction="row"
            spacing={1}
            sx={{ alignItems: "center", minWidth: 0 }}
          >
            <IsKeyTag isKey={initiative.is_key} />
            <Box sx={{ flexGrow: 1, minWidth: 0 }}>
              <EntityNameOneLineComponent name={initiative.name} />
            </Box>
            <InitiativeToneChip {...initiativeStanding(initiative, measures)} />
          </Stack>
          <InitiativeMetaText>
            {dates}, {initiativeTimePassed(initiative, props.today).left}
          </InitiativeMetaText>
          <Stack
            direction="row"
            useFlexGap
            sx={{ flexWrap: "wrap", columnGap: 2.5, rowGap: 0.5 }}
          >
            {ROLES.map(({ role, label }) => {
              const ofRole = measures.filter((it) => it.measure.role === role);
              return ofRole.length === 0 ? null : (
                <InitiativeStateBlocks
                  key={role}
                  label={label}
                  entries={ofRole}
                />
              );
            })}
          </Stack>
        </Stack>
      </EntityLink>
    </EntityCard>
  );
}

const ROLES = [
  { role: InitiativeMeasureRole.OUTCOME, label: "Outcomes" },
  { role: InitiativeMeasureRole.EFFORT, label: "Efforts" },
];

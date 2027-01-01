import type { InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { InitiativeMeasureRole } from "@jupiter/webapi-client";
import { Box, Stack, Typography } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { initiativeStanding } from "#/core/apps/initiatives/standing";
import { InitiativeMeasureList } from "#/core/apps/initiatives/sub/measure/component/measure-list";
import { initiativeTimePassed } from "#/core/apps/initiatives/time-passed";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { IsKeyTag } from "#/core/common/component/is-key-tag";
import type { WidgetProps } from "#/core/home/component/common";
import { WidgetNotConfiguredCard } from "#/core/home/component/widget-not-configured-card";
import { initiativeWidgetInitiativeRefId } from "#/core/home/sub/widget/root";
import { EntityLink } from "#/core/infra/component/entity-card";
import { StandardDivider } from "#/core/infra/component/standard-divider";

/** The one initiative the widget was set up with, with all its outcomes and efforts. */
export function InitiativeWidget(props: WidgetProps) {
  const refId = initiativeWidgetInitiativeRefId(props.properties!);
  const entry = props.initiatives!.chosen.find(
    ({ initiative }) => initiative.ref_id === refId,
  );
  if (entry === undefined) {
    return (
      <WidgetNotConfiguredCard
        title="No Initiative To Show"
        message="This widget has no initiative to show. Pick the one it should show in the widget's settings."
        settingsLocation={props.settingsLocation}
      />
    );
  }

  const { initiative } = entry;
  const { today } = props.topLevelInfo;
  const measures = entry.measures as InitiativeMeasureEntry[];
  const dates = initiativeDatesName(initiative.start_date, initiative.end_date);
  return (
    <>
      <EntityLink to={`/app/workspace/apps/initiatives/${initiative.ref_id}`}>
        <Stack spacing={0.5} sx={{ width: "100%", minWidth: 0 }}>
          <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
            <IsKeyTag isKey={initiative.is_key} />
            <Box sx={{ flexGrow: 1, minWidth: 0 }}>
              <EntityNameComponent
                name={initiative.name}
                sx={{ fontWeight: 600 }}
              />
            </Box>
            <InitiativeToneChip {...initiativeStanding(initiative, measures)} />
          </Stack>
          <InitiativeMetaText>
            {dates}, {initiativeTimePassed(initiative, today).left}
          </InitiativeMetaText>
        </Stack>
      </EntityLink>
      {measures.length === 0 && (
        <Typography sx={{ color: "text.secondary", px: 2 }}>
          It has no outcomes or efforts yet.
        </Typography>
      )}
      {ROLES.map(({ role, title }) => {
        const entries = measures.filter((it) => it.measure.role === role);
        return entries.length === 0 ? null : (
          <Box key={role} component="section" aria-label={title}>
            <StandardDivider title={title} size="large" />
            <InitiativeMeasureList
              initiativeRefId={initiative.ref_id}
              range={initiativeRange(initiative)}
              entries={entries}
              today={today}
              withoutCheckpoints
            />
          </Box>
        );
      })}
    </>
  );
}

const ROLES = [
  { role: InitiativeMeasureRole.OUTCOME, title: "Outcomes" },
  { role: InitiativeMeasureRole.EFFORT, title: "Efforts" },
];

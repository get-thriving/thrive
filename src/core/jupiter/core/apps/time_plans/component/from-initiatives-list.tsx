import { WorkspaceFeature } from "@jupiter/webapi-client";
import { Box, Typography } from "@mui/material";
import { useContext } from "react";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { initiativeDatesName } from "#/core/apps/initiatives/initiative-date";
import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { initiativeStatusName } from "#/core/apps/initiatives/status";
import { InitiativeMeasureRow } from "#/core/apps/initiatives/sub/measure/component/measure-row";
import type { PlannableInitiative } from "#/core/apps/time_plans/from-initiatives";
import { EntityCard, EntityFakeLink } from "#/core/infra/component/entity-card";
import { EntityStack2 } from "#/core/infra/component/entity-stack";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface FromInitiativesListProps {
  groups: PlannableInitiative[];
  /** The links to what is picked. */
  picked: Set<string>;
  onPick: (link: string) => void;
}

/**
 * What a time plan can have from each initiative, to pick from. Something in two
 * initiatives is under both, and picked in both.
 */
export function FromInitiativesList(props: FromInitiativesListProps) {
  const { today, workspace } = useContext(TopLevelInfoContext);
  const hasLifePlan = isWorkspaceFeatureAvailable(
    workspace,
    WorkspaceFeature.LIFE_PLAN,
  );
  return props.groups.map((group) => {
    const { initiative, goal, aspect } = group.entry;
    return (
      <Box
        key={initiative.ref_id}
        component="section"
        aria-label={initiative.name}
        sx={{ containerType: "inline-size", paddingTop: 1 }}
      >
        <Typography component="h3" sx={{ fontWeight: 600 }}>
          {initiative.name}
        </Typography>
        <Box sx={{ paddingBottom: 1 }}>
          <InitiativeMetaText>
            {[
              hasLifePlan ? (goal ?? aspect)?.name : undefined,
              initiativeDatesName(initiative.start_date, initiative.end_date),
              initiativeStatusName(initiative.status),
            ]
              .filter((it) => it !== undefined)
              .join(", ")}
          </InitiativeMetaText>
        </Box>
        <EntityStack2>
          {group.offered.map((entry) => {
            const link = entry.measure.subject;
            return (
              <EntityCard
                key={entry.measure.ref_id}
                entityId={`from-initiative-${entry.measure.ref_id}`}
                allowSelect
                selected={props.picked.has(link)}
                onClick={() => props.onPick(link)}
              >
                <EntityFakeLink>
                  <InitiativeMeasureRow
                    entry={entry}
                    range={initiativeRange(initiative)}
                    today={today}
                  />
                </EntityFakeLink>
              </EntityCard>
            );
          })}
        </EntityStack2>
        <Names title="In this plan already" names={group.planned} />
        <Names title="Nothing to do in this period" names={group.notDue} />
      </Box>
    );
  });
}

function Names(props: { title: string; names: string[] }) {
  return (
    props.names.length > 0 && (
      <Typography sx={{ color: "text.secondary", paddingTop: 1 }}>
        {props.title}: {props.names.join(", ")}.
      </Typography>
    )
  );
}

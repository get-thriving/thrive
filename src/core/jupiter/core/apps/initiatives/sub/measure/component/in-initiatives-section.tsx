import type { InitiativeMeasureFindForSubjectResultEntry } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import ExploreOutlinedIcon from "@mui/icons-material/ExploreOutlined";
import { Box } from "@mui/material";
import { useContext } from "react";

import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { InitiativeMeasureRow } from "#/core/apps/initiatives/sub/measure/component/measure-row";
import { addToInitiativeLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { initiativeMeasureRoleName } from "#/core/apps/initiatives/sub/measure/role";
import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import { countSummary } from "#/core/infra/component/count-summary";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import {
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface InInitiativesSectionProps {
  /** Unique in the panel it is in. */
  id: string;
  subject: InitiativeSubjectLink;
  entries: InitiativeMeasureFindForSubjectResultEntry[];
  /** Whether it can be added to one: who can see it can, unless it is archived. */
  canAdd: boolean;
}

/**
 * The section with the initiatives a metric, smart list, big plan, habit or chore is
 * in, on its page, with what it is there for and how it is going.
 */
export function InInitiativesSection(props: InInitiativesSectionProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  if (
    !isWorkspaceFeatureAvailable(
      topLevelInfo.workspace,
      WorkspaceFeature.INITIATIVES,
    )
  ) {
    return null;
  }
  return (
    <StrataSection
      id={props.id}
      items={props.entries.length}
      title="Initiatives"
      summary={countSummary(props.entries.length, "initiative", "initiatives")}
      actions={
        <SectionActions
          id={`${props.id}-actions`}
          topLevelInfo={topLevelInfo}
          inputsEnabled={props.canAdd}
          actions={[
            NavSingle({
              text: "Add To Initiative",
              link: addToInitiativeLocation(props.subject),
            }),
          ]}
        />
      }
    >
      <Box sx={{ containerType: "inline-size" }}>
        <EntityStack>
          {sortInitiativesNaturally(props.entries).map(
            ({ initiative, measure }) => (
              <EntityCard
                key={measure.measure.ref_id}
                entityId={`in-initiative-${initiative.ref_id}`}
              >
                <EntityLink
                  to={`/app/workspace/apps/initiatives/${initiative.ref_id}`}
                >
                  <InitiativeMeasureRow
                    entry={measure}
                    range={initiativeRange(initiative)}
                    today={topLevelInfo.today}
                    as={{
                      icon: (
                        <ExploreOutlinedIcon color="action" fontSize="small" />
                      ),
                      name: initiative.name,
                      role: initiativeMeasureRoleName(measure.measure.role),
                    }}
                  />
                </EntityLink>
              </EntityCard>
            ),
          )}
        </EntityStack>
      </Box>
    </StrataSection>
  );
}

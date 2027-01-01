import type { InitiativeFindResultEntry } from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";
import { useContext } from "react";

import { InitiativeList } from "#/core/apps/initiatives/component/list";
import type { InitiativePlace } from "#/core/apps/initiatives/new-initiative";
import { newInitiativeInLocation } from "#/core/apps/initiatives/new-initiative";
import { sortInitiativesNaturally } from "#/core/apps/initiatives/root";
import { initiativeStatusesSummary } from "#/core/apps/initiatives/status";
import {
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";

interface InitiativeLifePlanSectionProps {
  /** Unique in the panel it is in. */
  id: string;
  /** The part of the life plan, which a new one goes in. */
  place: InitiativePlace;
  entries: InitiativeFindResultEntry[];
  inputsEnabled: boolean;
}

/** The section with the initiatives of an aspect, a chapter or a goal, on its page. */
export function InitiativeLifePlanSection(
  props: InitiativeLifePlanSectionProps,
) {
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
      summary={initiativeStatusesSummary(
        props.entries.map(({ initiative }) => initiative.status),
      )}
      actions={
        <SectionActions
          id={`${props.id}-actions`}
          topLevelInfo={topLevelInfo}
          inputsEnabled={props.inputsEnabled}
          actions={[
            NavSingle({
              text: "New Initiative",
              link: newInitiativeInLocation(props.place),
            }),
          ]}
        />
      }
    >
      <InitiativeList
        entries={sortInitiativesNaturally(props.entries)}
        today={topLevelInfo.today}
      />
    </StrataSection>
  );
}

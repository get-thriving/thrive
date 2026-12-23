import type { ADate, EntitySummary } from "@jupiter/webapi-client";
import type { ReactNode } from "react";

import { SlimChip } from "#/core/infra/component/chips";
import { EntityFakeLink, EntityLink } from "#/core/infra/component/entity-card";
import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import { MatchSnippet } from "#/core/common/component/match-snippet";
import { workspaceEntityPlace } from "#/core/common/workspace-entity-path";

export interface EntitySummaryLinkProps {
  today: ADate;
  summary: EntitySummary;
  hideModifiedTime?: boolean;
  removed?: boolean;
  children?: ReactNode;
}

export function EntitySummaryLink({
  summary,
  today,
  hideModifiedTime,
  removed,
  children,
}: EntitySummaryLinkProps) {
  const commonSequence = (
    <>
      <MatchSnippet snippet={summary.name} />
      {summary.archived && summary.archived_time && (
        <TimeDiffTag
          today={today}
          labelPrefix="Archived"
          collectionTime={summary.archived_time}
        />
      )}
      {!summary.archived && summary.last_modified_time && !hideModifiedTime && (
        <TimeDiffTag
          today={today}
          labelPrefix="Modified"
          collectionTime={summary.last_modified_time}
        />
      )}
      {children}
    </>
  );

  if (removed) {
    return (
      <EntityFakeLink>
        <SlimChip label={"Removed Entity"} color={"primary"} />
        {commonSequence}
      </EntityFakeLink>
    );
  }

  const place = workspaceEntityPlace(
    summary.entity_tag,
    summary.ref_id,
    summary.parent_ref_id,
  );
  if (place === null) {
    // Something with no page of its own is still listed, by name.
    return <EntityFakeLink>{commonSequence}</EntityFakeLink>;
  }

  return (
    <EntityLink to={place.path}>
      <SlimChip label={place.label} color={"primary"} />
      {commonSequence}
    </EntityLink>
  );
}

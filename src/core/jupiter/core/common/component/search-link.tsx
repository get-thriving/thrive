import type { ADate, SearchMatch } from "@jupiter/webapi-client";
import { Box } from "@mui/material";

import { SlimChip } from "#/core/infra/component/chips";
import { EntityFakeLink, EntityLink } from "#/core/infra/component/entity-card";
import { TimeDiffTag } from "#/core/common/component/time-diff-tag";
import { MatchSnippet } from "#/core/common/component/match-snippet";
import { workspaceEntityPlace } from "#/core/common/workspace-entity-path";

export interface SearchMatchLinkProps {
  today: ADate;
  match: SearchMatch;
  hideModifiedTime?: boolean;
  removed?: boolean;
}

/** Search result row: same entity routes as {@link EntitySummaryLink}, with FTS name + note snippets. */
export function SearchMatchLink({
  match,
  today,
  hideModifiedTime,
  removed,
}: SearchMatchLinkProps) {
  const summary = match.summary;
  const nameLine =
    match.name_snippet.length > 0 ? match.name_snippet : summary.name;

  const commonSequence = (
    <>
      <MatchSnippet snippet={nameLine} />
      {match.note_snippet.length > 0 && (
        <Box
          component="div"
          sx={{
            typography: "body2",
            color: "text.secondary",
            mt: 0.5,
            pl: 0.25,
          }}
        >
          <MatchSnippet snippet={match.note_snippet} />
        </Box>
      )}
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

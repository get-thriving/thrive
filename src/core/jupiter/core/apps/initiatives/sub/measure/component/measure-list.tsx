import type { ADate, InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { Box, Stack, Typography } from "@mui/material";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { dayName } from "#/core/apps/initiatives/initiative-date";
import { InitiativeCheckpoints } from "#/core/apps/initiatives/sub/measure/component/checkpoints";
import { InitiativeProgressBar } from "#/core/apps/initiatives/sub/measure/component/progress-bar";
import { InitiativeSubjectIcon } from "#/core/apps/initiatives/sub/measure/component/subject-icon";
import {
  initiativeProgressStateName,
  initiativeProgressStateTone,
} from "#/core/apps/initiatives/sub/measure/progress-state";
import {
  initiativeSubjectKind,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import { measureEntryFacts } from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  targetToDraft,
  type InitiativeRange,
} from "#/core/apps/initiatives/sub/measure/target-draft";
import { targetHint } from "#/core/apps/initiatives/sub/measure/target-hints";
import {
  currentWords,
  targetWords,
} from "#/core/apps/initiatives/sub/measure/target-words";
import { EntityNameComponent } from "#/core/common/component/entity-name";
import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";

interface InitiativeMeasureListProps {
  initiativeRefId: string;
  range: InitiativeRange;
  entries: InitiativeMeasureEntry[];
  today: ADate;
}

// A panel can be narrow on a big screen too, so the rows go by their own width.
const NARROW = "@container (max-width: 30rem)";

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
                <MeasureRow {...props} entry={entry} />
              </EntityLink>
              <InitiativeCheckpoints
                entry={entry}
                range={props.range}
                today={props.today}
              />
            </Stack>
          </EntityCard>
        ))}
      </EntityStack>
    </Box>
  );
}

interface MeasureRowProps extends InitiativeMeasureListProps {
  entry: InitiativeMeasureEntry;
}

function MeasureRow(props: MeasureRowProps) {
  const { entry } = props;
  const facts = measureEntryFacts(entry);
  const tag = parseInitiativeSubject(entry.measure.subject)!.tag;
  if (facts === null || !entry.progress) {
    return (
      <Stack direction="row" spacing={1} sx={{ alignItems: "center" }}>
        <InitiativeSubjectIcon tag={tag} color="disabled" />
        <Typography color="text.secondary">
          A {initiativeSubjectKind(tag).name.toLowerCase()} you can no longer
          see
        </Typography>
      </Stack>
    );
  }
  const { state } = entry.progress;
  const hint = targetHint(
    facts,
    targetToDraft(entry.measure.target, props.range),
    props.range,
    props.today,
  );
  const current = currentWords(entry);
  return (
    <Box
      sx={{
        display: "grid",
        width: "100%",
        columnGap: 1.5,
        rowGap: 0.25,
        alignItems: "center",
        gridTemplateColumns: "1.25rem minmax(0, 1fr) 10.5rem 6rem",
        gridTemplateAreas: '"icon name bar state" "icon target current state"',
        [NARROW]: {
          gridTemplateColumns: "1.25rem minmax(0, 1fr) auto",
          gridTemplateAreas:
            '"icon name state" "icon bar bar" "icon target current"',
        },
      }}
    >
      <Box sx={{ gridArea: "icon", display: "flex", alignSelf: "start" }}>
        <InitiativeSubjectIcon
          tag={tag}
          color="action"
          titleAccess={initiativeSubjectKind(tag).name}
        />
      </Box>
      <Box sx={{ gridArea: "name", minWidth: 0 }}>
        <EntityNameComponent name={facts.name} />
      </Box>
      <Box sx={{ gridArea: "target", minWidth: 0, lineHeight: 1 }}>
        <InitiativeMetaText>
          {targetWords(entry, props.range.end)}
          {hint?.isWarning === true && <WarningText text={hint.text} />}
        </InitiativeMetaText>
      </Box>
      <Box sx={{ gridArea: "bar" }}>
        <InitiativeProgressBar
          entry={entry}
          label={`${facts.name}: ${current}`}
        />
      </Box>
      <Box sx={{ gridArea: "current", lineHeight: 1 }}>
        <InitiativeMetaText strong>{current}</InitiativeMetaText>
        {entry.progress.holding_until && (
          <InitiativeMetaText>
            , to {dayName(entry.progress.holding_until)}
          </InitiativeMetaText>
        )}
      </Box>
      <Box sx={{ gridArea: "state", justifySelf: "end", lineHeight: 1 }}>
        <InitiativeToneChip
          text={initiativeProgressStateName(state)}
          tone={initiativeProgressStateTone(state)}
        />
      </Box>
    </Box>
  );
}

function WarningText(props: { text: string }) {
  return (
    <Box component="span" sx={{ display: "block", color: "warning.main" }}>
      {props.text}
    </Box>
  );
}

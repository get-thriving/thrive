import type { ADate, InitiativeMeasureEntry } from "@jupiter/webapi-client";
import { Box, Stack, Typography } from "@mui/material";
import type { ReactNode } from "react";

import { InitiativeMetaText } from "#/core/apps/initiatives/component/meta-text";
import { InitiativeToneChip } from "#/core/apps/initiatives/component/tone-chip";
import { dayName } from "#/core/apps/initiatives/initiative-date";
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

interface InitiativeMeasureRowProps {
  entry: InitiativeMeasureEntry;
  range: InitiativeRange;
  today: ADate;
  /** What to show it as, when it is not as what it is of: as the initiative it is in. */
  as?: { icon: ReactNode; name: string; role: string };
}

// A panel can be narrow on a big screen too, so the rows go by the width of the
// list they are in.
const NARROW = "@container (max-width: 30rem)";

/** An outcome or an effort in a row: what it is, what is wanted and how it is going. */
export function InitiativeMeasureRow(props: InitiativeMeasureRowProps) {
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
  const name = props.as?.name ?? facts.name;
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
        {props.as?.icon ?? (
          <InitiativeSubjectIcon
            tag={tag}
            color="action"
            titleAccess={initiativeSubjectKind(tag).name}
          />
        )}
      </Box>
      <Box sx={{ gridArea: "name", minWidth: 0 }}>
        <EntityNameComponent name={name} />
      </Box>
      <Box sx={{ gridArea: "target", minWidth: 0, lineHeight: 1 }}>
        <InitiativeMetaText>
          {props.as !== undefined && `${props.as.role}: `}
          {targetWords(entry, props.range.end)}
          {hint?.isWarning === true && <WarningText text={hint.text} />}
        </InitiativeMetaText>
      </Box>
      <Box sx={{ gridArea: "bar" }}>
        <InitiativeProgressBar entry={entry} label={`${name}: ${current}`} />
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

import { Alert, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";

import type { SyncChange } from "#/core/common/sync-change";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface SyncSectionProps {
  /** What the entity is, as its ids name it: `habit` gives `habit-sync`. */
  kind: string;
  /** What the entity is, as a person would call it. */
  noun: string;
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  /** Since when it has moved away from what its tasks were made from. */
  pendingSince: string | null;
  /** What a sync would carry to its tasks. */
  changes: SyncChange[];
}

/** How long ago a time was, as a person would say it. */
export function sinceWhen(time: string): string {
  return DateTime.fromISO(time).toRelative() ?? time;
}

/**
 * Whether an entity's inbox tasks are made from it as it is (ADR 0029). An
 * edit changes the entity alone; this says what its tasks still have, and
 * syncs them, or puts the entity back as they have it. The route takes the
 * `gen` and `put-back` intents.
 */
export function SyncSection(props: SyncSectionProps) {
  const pending = props.pendingSince !== null;
  return (
    <StrataSection
      id={`${props.kind}-sync`}
      title="Sync"
      summary={
        props.pendingSince === null
          ? "in sync"
          : `waiting since ${sinceWhen(props.pendingSince)}`
      }
      actions={
        <SectionActions
          id={`${props.kind}-sync-actions`}
          topLevelInfo={props.topLevelInfo}
          inputsEnabled={props.inputsEnabled}
          actions={[
            ActionSingle({
              id: `${props.kind}-sync-now`,
              text: "Sync now",
              value: "gen",
              highlight: pending,
            }),
            ...(pending
              ? [
                  ActionSingle({
                    id: `${props.kind}-put-back`,
                    text: "Put back",
                    value: "put-back",
                    highlight: false,
                  }),
                ]
              : []),
          ]}
        />
      }
    >
      {pending ? (
        <Stack spacing={1} useFlexGap>
          <Alert severity="warning" variant="outlined">
            This {props.noun}&apos;s tasks don&apos;t have these changes yet.
            Sync now to bring them up to date, or Put back to undo the changes.
          </Alert>
          <Stack component="ul" spacing={0.5} sx={{ m: 0, pl: 2.5 }}>
            {props.changes.map((change) => (
              <Typography
                key={change.what}
                component="li"
                variant="body2"
                data-sync-change={change.what}
              >
                <strong>{change.what}</strong>: {change.from} → {change.to}
              </Typography>
            ))}
          </Stack>
        </Stack>
      ) : (
        <Typography variant="body2" color="text.secondary">
          Its tasks are made from the {props.noun} as it is. Sync now makes them
          again anyway, such as a task that was removed.
        </Typography>
      )}
    </StrataSection>
  );
}

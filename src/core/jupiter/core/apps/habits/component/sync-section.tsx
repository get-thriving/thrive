import type { Habit } from "@jupiter/webapi-client";
import { Alert, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";

import { habitSyncChanges } from "#/core/apps/habits/sync-changes";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import type { TopLevelInfo } from "#/core/infra/top-level-context";

interface HabitSyncSectionProps {
  topLevelInfo: TopLevelInfo;
  inputsEnabled: boolean;
  habit: Habit;
}

/** How long ago a time was, as a person would say it. */
export function sinceWhen(time: string): string {
  return DateTime.fromISO(time).toRelative() ?? time;
}

/**
 * Whether a habit's inbox tasks are made from it as it is (ADR 0029). An
 * edit changes the habit alone; this says what its tasks still have, and
 * syncs them, or puts the habit back as they have it.
 */
export function HabitSyncSection(props: HabitSyncSectionProps) {
  const pendingSince = props.habit.sync_pending_since ?? null;
  const changes = pendingSince === null ? [] : habitSyncChanges(props.habit);

  return (
    <StrataSection
      id="habit-sync"
      title="Sync"
      summary={
        pendingSince === null
          ? "in sync"
          : `waiting since ${sinceWhen(pendingSince)}`
      }
      actions={
        <SectionActions
          id="habit-sync-actions"
          topLevelInfo={props.topLevelInfo}
          inputsEnabled={props.inputsEnabled}
          actions={[
            ActionSingle({
              id: "habit-sync-now",
              text: "Sync now",
              value: "gen",
              highlight: pendingSince !== null,
            }),
            ...(pendingSince === null
              ? []
              : [
                  ActionSingle({
                    id: "habit-put-back",
                    text: "Put back",
                    value: "put-back",
                    highlight: false,
                  }),
                ]),
          ]}
        />
      }
    >
      {pendingSince === null ? (
        <Typography variant="body2" color="text.secondary">
          Its tasks are made from the habit as it is. Sync now makes them again
          anyway, such as a task that was removed.
        </Typography>
      ) : (
        <Stack spacing={1} useFlexGap>
          <Alert severity="warning" variant="outlined">
            Its tasks still have what they were made from. Sync now makes this
            period&apos;s tasks again from the habit, or Put back undoes the
            edits.
          </Alert>
          <Stack component="ul" spacing={0.5} sx={{ m: 0, pl: 2.5 }}>
            {changes.map((change) => (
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
      )}
    </StrataSection>
  );
}

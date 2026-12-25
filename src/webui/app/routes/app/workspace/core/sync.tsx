import type { Habit } from "@jupiter/webapi-client";
import { DocsHelpSubject } from "@jupiter/webapi-client";
import { Button, Stack, Typography } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { Form, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { EntityNameComponent } from "@jupiter/core/common/component/entity-name";
import { sinceWhen } from "@jupiter/core/apps/habits/component/sync-section";
import { habitSyncChanges } from "@jupiter/core/apps/habits/sync-changes";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityNoNothingCard } from "@jupiter/core/infra/component/entity-no-nothing-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { strataTrunkLabel } from "@jupiter/core/infra/strata/strata-trunk-label";

const ActionSchema = z.discriminatedUnion("intent", [
  z.object({ intent: z.literal("sync"), refId: z.string() }),
  z.object({ intent: z.literal("sync-all") }),
]);

export const handle = {
  displayType: DisplayType.TRUNK,
  label: strataTrunkLabel,
};

type ApiClient = Awaited<ReturnType<typeof getLoggedInApiClient>>;

/** The habits edited since their tasks were made, the oldest edit first. */
async function pendingHabits(apiClient: ApiClient): Promise<Array<Habit>> {
  const result = await apiClient.habits.habitFind({
    allow_archived: false,
    include_tags: false,
    include_notes: false,
    include_life_plan: false,
    include_inbox_tasks: false,
  });
  return result.entries
    .map((entry) => entry.habit)
    .filter((habit) => habit.sync_pending_since)
    .sort((a, b) =>
      (a.sync_pending_since ?? "").localeCompare(b.sync_pending_since ?? ""),
    );
}

/** What is waiting to be synced (ADR 0029): the habits edited since. */
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  return { habits: await pendingHabits(apiClient) };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, ActionSchema);

  try {
    switch (form.intent) {
      case "sync": {
        await apiClient.habits.habitRegen({ ref_id: form.refId });
        return noErrorNoData();
      }

      case "sync-all": {
        // One by one, the oldest edit first, as the list shows them.
        for (const habit of await pendingHabits(apiClient)) {
          await apiClient.habits.habitRegen({ ref_id: habit.ref_id });
        }
        return noErrorNoData();
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Sync() {
  const { habits } = useLoaderDataSafeForAnimation<typeof loader>();
  const navigation = useNavigation();
  const idle = navigation.state === "idle";

  return (
    <EntityPanel
      kind="trunk"
      key={"core/sync"}
      returnLocation="/app/workspace"
      actions={
        habits.length > 1 ? (
          <Form method="post">
            <Button
              id="sync-all"
              type="submit"
              name="intent"
              value="sync-all"
              variant="contained"
              size="small"
              disabled={!idle}
            >
              Sync all
            </Button>
          </Form>
        ) : undefined
      }
    >
      <NestingAwareBlock>
        {habits.length === 0 && (
          <EntityNoNothingCard
            title="All Synced"
            message="Every habit's tasks are made from it as it is. An edit to one shows here until it is synced."
            helpSubject={DocsHelpSubject.ROOT}
          />
        )}

        <EntityStack>
          {habits.map((habit) => (
            <EntityCard
              entityId={`sync-habit-${habit.ref_id}`}
              key={`sync-habit-${habit.ref_id}`}
            >
              <Stack spacing={0.5} sx={{ flex: 1, minWidth: 0 }}>
                <EntityLink
                  to={`/app/workspace/apps/habits/habits/${habit.ref_id}`}
                >
                  <EntityNameComponent name={habit.name} />
                  <Typography variant="body2" color="text.secondary">
                    Habit, edited {sinceWhen(habit.sync_pending_since!)}
                  </Typography>
                </EntityLink>
                <Typography
                  variant="body2"
                  component="div"
                  data-sync-changes={habit.ref_id}
                >
                  {habitSyncChanges(habit)
                    .map(
                      (change) =>
                        `${change.what}: ${change.from} → ${change.to}`,
                    )
                    .join(" · ")}
                </Typography>
              </Stack>
              <Form method="post">
                <input type="hidden" name="refId" value={habit.ref_id} />
                <Button
                  type="submit"
                  name="intent"
                  value="sync"
                  size="small"
                  variant="outlined"
                  disabled={!idle}
                  aria-label={`Sync ${habit.name}`}
                >
                  Sync
                </Button>
              </Form>
            </EntityCard>
          ))}
        </EntityStack>
      </NestingAwareBlock>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading what waits to be synced!`,
});

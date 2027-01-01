import {
  GoalSummary,
  NamedEntityTag,
  AspectSummary,
  type Tag,
} from "@jupiter/webapi-client";
import { Box, FormControl, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { InitiativeLifePlanSection } from "#/core/apps/initiatives/component/life-plan-section";
import { loadInitiativesForLifePlan } from "#/core/apps/initiatives/load-for-life-plan.server";
import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
import { GoalSelect } from "#/core/apps/life_plan/sub/goals/components/select";
import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation as useLoaderDataForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({
    row: z.literal("placement"),
    aspect: z.string(),
    parentGoal: z.string().optional().default(""),
  }),
]);

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("create-note"),
  }),
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAFLET,
  label: strataEntityLabel("Goal"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const summaryPromise = apiClient.application.getSummaries({
      include_workspace: true,
      include_aspects: true,
      include_goals: true,
    });
    const [summaryResponse, initiatives, allTags, response] = await Promise.all(
      [
        summaryPromise,
        summaryPromise.then(({ workspace }) =>
          loadInitiativesForLifePlan(apiClient, workspace!, {
            filter_goal_ref_ids: [id],
          }),
        ),
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        apiClient.lifePlan.goalLoad({
          ref_id: id,
          allow_archived: true,
        }),
      ],
    );

    return {
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      allGoals: summaryResponse.goals as Array<GoalSummary>,
      goal: response.goal,
      tags: response.tags,
      note: response.note ?? null,
      allTags: allTags.tags,
      initiatives,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its list shows it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.lifePlan.goalUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        aspect_ref_id:
          row.row === "placement"
            ? { should_change: true, value: row.aspect }
            : { should_change: false },
        parent_goal_ref_id:
          row.row === "placement"
            ? {
                should_change: true,
                value: row.parentGoal === "" ? null : row.parentGoal,
              }
            : { should_change: false },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.GOAL, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/life-plan/goals/${id}`);
      }

      case "archive": {
        await apiClient.lifePlan.goalArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/goals`);
      }

      case "remove": {
        await apiClient.lifePlan.goalRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/goals`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function GoalView() {
  const loaderData = useLoaderDataForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();
  const navigation = useNavigation();

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.goal.archived;
  const rowAction = `/app/workspace/apps/life-plan/goals/${loaderData.goal.ref_id}`;
  // A goal's parent is of its aspect: moving it to another clears the
  // parent, so the two save together.
  const placement = useInlineRow({
    action: rowAction,
    row: "placement",
    saved: {
      aspect: loaderData.goal.aspect_ref_id as string,
      parentGoal: (loaderData.goal.parent_goal_ref_id ?? null) as string | null,
    },
    toFields: (value: { aspect: string; parentGoal: string | null }) => ({
      aspect: value.aspect,
      parentGoal: value.parentGoal ?? "",
    }),
  });

  const parentGoalCandidates = loaderData.allGoals.filter(
    (g) => g.ref_id !== loaderData.goal.ref_id,
  );

  return (
    <EntityPanel
      kind="leaflet"
      sectionsPanelId="life-plan-goal"
      key={`goal-${loaderData.goal.ref_id}`}
      entityType={NamedEntityTag.GOAL}
      entityRefId={loaderData.goal.ref_id}
      fakeKey={`goals-${loaderData.goal.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.goal.archived}
      returnLocation="/app/workspace/apps/life-plan/goals"
    >
      <GlobalError actionResult={actionData} />

      <StrataSection id="goal-properties-section" fixed title="Properties">
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
          <Box sx={{ flexGrow: 3, minWidth: 0 }}>
            <InlineTextRow
              action={rowAction}
              row="name"
              field="name"
              label="Name"
              saved={loaderData.goal.name}
              inputsEnabled={inputsEnabled}
              validate={needsText("A goal needs a name")}
            />
          </Box>

          <FormControl fullWidth sx={{ flexGrow: 2, minWidth: 0 }}>
            <TagsEditor
              name="tags"
              label={null}
              aloneOnLine={!isBigScreen}
              allTags={loaderData.allTags}
              defaultValue={loaderData.tags.map((tag: Tag) => tag.ref_id)}
              inputsEnabled={inputsEnabled}
              owner={entityLinkStd(NamedEntityTag.GOAL, loaderData.goal.ref_id)}
            />
          </FormControl>
        </Stack>

        <InlineRowField
          id="placement"
          label="Aspect and parent"
          row={placement}
        >
          <Stack spacing={1}>
            <FormControl fullWidth>
              <AspectSelect
                name="aspect"
                label="Aspect"
                inputsEnabled={inputsEnabled}
                disabled={false}
                allAspects={loaderData.allAspects}
                value={placement.value.aspect}
                onChange={(aspect) =>
                  placement.commit({ aspect, parentGoal: null })
                }
              />
            </FormControl>

            <FormControl fullWidth>
              <GoalSelect
                name="parentGoal"
                label="Parent Goal"
                inputsEnabled={inputsEnabled}
                disabled={false}
                onlyForAspect={placement.value.aspect}
                allGoals={parentGoalCandidates}
                value={placement.value.parentGoal}
                onChange={(parentGoal) =>
                  placement.commit({ ...placement.value, parentGoal })
                }
              />
            </FormControl>
          </Stack>
        </InlineRowField>
      </StrataSection>

      <InitiativeLifePlanSection
        id="goal-initiatives"
        place={{
          aspectRefId: loaderData.goal.aspect_ref_id,
          goalRefId: loaderData.goal.ref_id,
        }}
        entries={loaderData.initiatives}
        inputsEnabled={inputsEnabled}
      />

      <StrataSection
        id="goal-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="goal-note"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  text: "Create Note",
                  value: "create-note",
                  highlight: false,
                }),
              ]}
            />
          )
        }
      >
        {loaderData.note && (
          <EntityNoteEditor
            initialNote={loaderData.note}
            inputsEnabled={inputsEnabled}
          />
        )}
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/life-plan/goals",
  ParamsSchema,
  {
    notFound: () => `Could not find the goal!`,
    error: () => `There was an error loading the goal! Please try again!`,
  },
);

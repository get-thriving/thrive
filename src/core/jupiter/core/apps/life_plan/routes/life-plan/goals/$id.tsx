import {
  GoalSummary,
  NamedEntityTag,
  AspectSummary,
  type Tag,
} from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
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

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string(),
    aspect: z.string(),
    parent_goal: z.string().optional().default(""),
  }),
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
    const [summaryResponse, allTags, response] = await Promise.all([
      apiClient.application.getSummaries({
        include_aspects: true,
        include_goals: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.lifePlan.goalLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      allGoals: summaryResponse.goals as Array<GoalSummary>,
      goal: response.goal,
      tags: response.tags,
      note: response.note ?? null,
      allTags: allTags.tags,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "update": {
        const current = await apiClient.lifePlan.goalLoad({
          ref_id: id,
          allow_archived: true,
        });
        const nextParentGoalRefId =
          form.parent_goal === "" ? null : form.parent_goal;

        await apiClient.lifePlan.goalUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          aspect_ref_id: {
            should_change: form.aspect !== current.goal.aspect_ref_id,
            value: form.aspect,
          },
          parent_goal_ref_id: {
            should_change:
              nextParentGoalRefId !== current.goal.parent_goal_ref_id,
            value: nextParentGoalRefId,
          },
        });

        return redirect(`/app/workspace/apps/life-plan/goals/${id}`);
      }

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

      default:
        throw new Response("Bad Intent", { status: 500 });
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

  const [selectedAspectRefId, setSelectedAspectRefId] = useState<string>(
    loaderData.goal.aspect_ref_id,
  );
  const [selectedParentGoalRefId, setSelectedParentGoalRefId] = useState<
    string | null
  >(loaderData.goal.parent_goal_ref_id ?? null);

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

      <StrataSection
        id="goal-properties-section"
        fixed
        title="Properties"
        actions={
          <SectionActions
            id="goal-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Save",
                value: "update",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
          <FormControl fullWidth sx={{ flexGrow: 3 }}>
            <InputLabel htmlFor="name-input" id="name">
              Name
            </InputLabel>
            <OutlinedInput
              id="name-input"
              label="name"
              name="name"
              readOnly={!inputsEnabled}
              disabled={!inputsEnabled}
              defaultValue={loaderData.goal.name}
            />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>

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

        <FormControl fullWidth>
          <AspectSelect
            name="aspect"
            label="Aspect"
            inputsEnabled={inputsEnabled}
            disabled={false}
            allAspects={loaderData.allAspects}
            value={selectedAspectRefId}
            onChange={(newAspectRefId) => {
              setSelectedAspectRefId(newAspectRefId);
              setSelectedParentGoalRefId(null);
            }}
          />
          <FieldError actionResult={actionData} fieldName="/aspect_ref_id" />
        </FormControl>

        <FormControl fullWidth>
          <GoalSelect
            name="parent_goal"
            label="Parent Goal"
            inputsEnabled={inputsEnabled}
            disabled={false}
            onlyForAspect={selectedAspectRefId}
            allGoals={parentGoalCandidates}
            value={selectedParentGoalRefId}
            onChange={(newValue) => setSelectedParentGoalRefId(newValue)}
          />
          <FieldError
            actionResult={actionData}
            fieldName="/parent_goal_ref_id"
          />
        </FormControl>
      </StrataSection>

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

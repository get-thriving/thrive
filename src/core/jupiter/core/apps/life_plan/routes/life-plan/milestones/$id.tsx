import {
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
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { getSuggestedDatesForBigPlanMilestoneDate } from "#/core/common/suggested-date";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { DateInputWithSuggestions } from "#/core/infra/component/date-input-with-suggestions";
import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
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
    date: z.string(),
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
  label: strataEntityLabel("Milestone"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [summaryResponse, allTags, response] = await Promise.all([
      apiClient.application.getSummaries({
        include_aspects: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.lifePlan.milestoneLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      milestone: response.milestone,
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
        await apiClient.lifePlan.milestoneUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          aspect_ref_id: {
            should_change: true,
            value: form.aspect,
          },
          date: {
            should_change: true,
            value: form.date,
          },
        });

        return redirect(`/app/workspace/apps/life-plan/milestones/${id}`);
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.MILESTONE, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/life-plan/milestones/${id}`);
      }

      case "archive": {
        await apiClient.lifePlan.milestoneArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/milestones`);
      }

      case "remove": {
        await apiClient.lifePlan.milestoneRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/milestones`);
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function MilestoneView() {
  const loaderData = useLoaderDataForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();
  const navigation = useNavigation();

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.milestone.archived;

  return (
    <EntityPanel
      kind="leaflet"
      sectionsPanelId="life-plan-milestone"
      key={`milestone-${loaderData.milestone.ref_id}`}
      entityType={NamedEntityTag.MILESTONE}
      entityRefId={loaderData.milestone.ref_id}
      fakeKey={`milestones-${loaderData.milestone.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.milestone.archived}
      returnLocation="/app/workspace/apps/life-plan/milestones"
    >
      <GlobalError actionResult={actionData} />
      <StrataSection
        id="milestone-properties-section"
        fixed
        title="Properties"
        actions={
          <SectionActions
            id="milestone-properties"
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
              defaultValue={loaderData.milestone.name}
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
              owner={entityLinkStd(
                NamedEntityTag.MILESTONE,
                loaderData.milestone.ref_id,
              )}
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
            defaultValue={loaderData.milestone.aspect_ref_id}
          />
          <FieldError actionResult={actionData} fieldName="/aspect_ref_id" />
        </FormControl>

        <FormControl fullWidth>
          <InputLabel htmlFor="date-input" id="date" shrink margin="dense">
            Date
          </InputLabel>
          <DateInputWithSuggestions
            name="date"
            label="date"
            inputsEnabled={inputsEnabled}
            defaultValue={loaderData.milestone.date}
            suggestedDates={getSuggestedDatesForBigPlanMilestoneDate(
              topLevelInfo.today,
            )}
          />
          <FieldError actionResult={actionData} fieldName="/date" />
        </FormControl>
      </StrataSection>

      <StrataSection
        id="milestone-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="milestone-note"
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
  "/app/workspace/apps/life-plan/milestones",
  ParamsSchema,
  {
    notFound: (params) => `Could not find milestone with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading milestone with ID ${params.id}! Please try again!`,
  },
);

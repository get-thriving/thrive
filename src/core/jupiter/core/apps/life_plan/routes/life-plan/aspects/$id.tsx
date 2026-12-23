import type { AspectSummary, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext, useEffect, useState } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { isRootAspect } from "#/core/apps/life_plan/sub/aspects/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { AspectSelect } from "#/core/apps/life_plan/sub/aspects/component/select";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  SectionActions,
  ActionSingle,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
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
    parentAspectRefId: z.string().optional(),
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
  label: strataEntityLabel("Aspect"),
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
      apiClient.lifePlan.aspectLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      aspect: response.aspect,
      tags: response.tags,
      note: response.note,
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
        const current = await apiClient.lifePlan.aspectLoad({
          ref_id: id,
          allow_archived: true,
        });
        const nextParentAspectRefId = form.parentAspectRefId ?? null;

        await apiClient.lifePlan.aspectUpdate({
          ref_id: id,
          name: {
            should_change: true,
            value: form.name,
          },
          parent_aspect_ref_id: {
            should_change:
              nextParentAspectRefId !== current.aspect.parent_aspect_ref_id,
            value: nextParentAspectRefId,
          },
        });

        return redirect(`/app/workspace/apps/life-plan/aspects/${id}`);
      }

      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.ASPECT, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/life-plan/aspects/${id}`);
      }

      case "archive": {
        await apiClient.lifePlan.aspectArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/aspects`);
      }

      case "remove": {
        await apiClient.lifePlan.aspectRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/aspects`);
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

export default function Aspect() {
  const loaderData = useLoaderDataForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();
  const navigation = useNavigation();

  const fieldsEnabled = !loaderData.aspect.archived;
  const inputsEnabled = navigation.state === "idle" && fieldsEnabled;

  const parentAspect = loaderData.allAspects.find(
    (aspect) => aspect.ref_id === loaderData.aspect.parent_aspect_ref_id,
  );
  const [selectedAspect, setSelectedAspect] = useState(
    parentAspect === undefined
      ? loaderData.rootAspect.ref_id
      : parentAspect.ref_id,
  );

  useEffect(() => {
    const parentAspect = loaderData.allAspects.find(
      (aspect) => aspect.ref_id === loaderData.aspect.parent_aspect_ref_id,
    );
    setSelectedAspect(
      parentAspect === undefined
        ? loaderData.rootAspect.ref_id
        : parentAspect.ref_id,
    );
  }, [loaderData]);

  return (
    <EntityPanel
      kind="leaflet"
      sectionsPanelId="life-plan-aspect"
      key={`aspect-${loaderData.aspect.ref_id}`}
      entityType={NamedEntityTag.ASPECT}
      entityRefId={loaderData.aspect.ref_id}
      fakeKey={`aspects-${loaderData.aspect.ref_id}`}
      showArchiveAndRemoveButton={!isRootAspect(loaderData.aspect)}
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.aspect.archived}
      returnLocation="/app/workspace/apps/life-plan/aspects"
    >
      <GlobalError actionResult={actionData} />
      <StrataSection
        id="aspect-properties-section"
        fixed
        title="Properties"
        actions={
          <SectionActions
            id="aspect-properties"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                id: "aspect-update",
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
              readOnly={!fieldsEnabled}
              disabled={!fieldsEnabled}
              defaultValue={loaderData.aspect.name}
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
                NamedEntityTag.ASPECT,
                loaderData.aspect.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        {!isRootAspect(loaderData.aspect) && (
          <FormControl fullWidth>
            <AspectSelect
              name="parentAspectRefId"
              label="Parent Aspect"
              inputsEnabled={inputsEnabled}
              disabled={false}
              allAspects={loaderData.allAspects}
              value={selectedAspect}
              onChange={setSelectedAspect}
            />

            <FieldError
              actionResult={actionData}
              fieldName="/parent_aspect_ref_id"
            />
          </FormControl>
        )}
      </StrataSection>

      <StrataSection
        id="aspect-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="aspect-note"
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
          <>
            <EntityNoteEditor
              initialNote={loaderData.note}
              inputsEnabled={inputsEnabled}
            />
          </>
        )}
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/life-plan/aspects",
  ParamsSchema,
  {
    notFound: (params) => `Could not find aspect with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading aspect with ID ${params.id}! Please try again!`,
  },
);

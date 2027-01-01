import type { AspectSummary, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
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
import { isRootAspect } from "#/core/apps/life_plan/sub/aspects/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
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

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("parent"), parentAspectRefId: z.string() }),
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
  label: strataEntityLabel("Aspect"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const summaryPromise = apiClient.application.getSummaries({
      include_workspace: true,
      include_aspects: true,
    });
    const [summaryResponse, initiatives, allTags, response] = await Promise.all(
      [
        summaryPromise,
        summaryPromise.then(({ workspace }) =>
          loadInitiativesForLifePlan(apiClient, workspace!, {
            filter_aspect_ref_ids: [id],
          }),
        ),
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        apiClient.lifePlan.aspectLoad({
          ref_id: id,
          allow_archived: true,
        }),
      ],
    );

    return {
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      aspect: response.aspect,
      tags: response.tags,
      note: response.note,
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

  // A row stays on the aspect; the page loads again, as the tree shows it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.lifePlan.aspectUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        parent_aspect_ref_id:
          row.row === "parent"
            ? { should_change: true, value: row.parentAspectRefId }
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

  const rowAction = `/app/workspace/apps/life-plan/aspects/${loaderData.aspect.ref_id}`;
  const parent = useInlineRow({
    action: rowAction,
    row: "parent",
    saved:
      loaderData.aspect.parent_aspect_ref_id ?? loaderData.rootAspect.ref_id,
    toFields: (parentAspectRefId: string) => ({ parentAspectRefId }),
  });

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
      <StrataSection id="aspect-properties-section" fixed title="Properties">
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
          <Box sx={{ flexGrow: 3, minWidth: 0 }}>
            <InlineTextRow
              action={rowAction}
              row="name"
              field="name"
              label="Name"
              saved={loaderData.aspect.name}
              inputsEnabled={inputsEnabled}
              validate={needsText("An aspect needs a name")}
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
              owner={entityLinkStd(
                NamedEntityTag.ASPECT,
                loaderData.aspect.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        {!isRootAspect(loaderData.aspect) && (
          <InlineRowField id="parent" label="Parent Aspect" row={parent}>
            <FormControl fullWidth>
              <AspectSelect
                name="parentAspectRefId"
                label="Parent Aspect"
                inputsEnabled={inputsEnabled}
                disabled={false}
                allAspects={loaderData.allAspects}
                value={parent.value}
                onChange={(value) => parent.commit(value)}
              />
            </FormControl>
          </InlineRowField>
        )}
      </StrataSection>

      <InitiativeLifePlanSection
        id="aspect-initiatives"
        place={{ aspectRefId: loaderData.aspect.ref_id }}
        entries={loaderData.initiatives}
        inputsEnabled={inputsEnabled}
      />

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

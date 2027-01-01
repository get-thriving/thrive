import {
  LifePlan,
  MilestoneSummary,
  NamedEntityTag,
  AspectSummary,
  type Tag,
} from "@jupiter/webapi-client";
import { Box, FormControl, FormLabel, Stack } from "@mui/material";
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
  SectionActions,
  ActionSingle,
} from "#/core/infra/component/section-actions";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { PartialDateSelect } from "#/core/apps/life_plan/component/partial-date-select";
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

// How long typing a year must stop for before the dates are saved.
const TYPING_SAVE_AFTER_MS = 600;

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("aspect"), aspect: z.string() }),
  z.object({
    row: z.literal("dates"),
    startDate: z.string(),
    endDate: z.string(),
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
  label: strataEntityLabel("Chapter"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const summaryPromise = apiClient.application.getSummaries({
      include_workspace: true,
      include_life_plan: true,
      include_aspects: true,
      include_milestones: true,
    });
    const [summaryResponse, initiatives, allTags, response] = await Promise.all(
      [
        summaryPromise,
        summaryPromise.then(({ workspace }) =>
          loadInitiativesForLifePlan(apiClient, workspace!, {
            filter_chapter_ref_ids: [id],
          }),
        ),
        apiClient.tags.tagFind({
          allow_archived: false,
        }),
        apiClient.lifePlan.chapterLoad({
          ref_id: id,
          allow_archived: true,
        }),
      ],
    );

    return {
      lifePlan: summaryResponse.life_plan as LifePlan,
      allMilestones: summaryResponse.milestones as MilestoneSummary[],
      allAspects: summaryResponse.aspects as Array<AspectSummary>,
      rootAspect: summaryResponse.root_aspect as AspectSummary,
      chapter: response.chapter,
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
      await apiClient.lifePlan.chapterUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        aspect_ref_id:
          row.row === "aspect"
            ? { should_change: true, value: row.aspect }
            : { should_change: false },
        start_date:
          row.row === "dates"
            ? { should_change: true, value: row.startDate }
            : { should_change: false },
        end_date:
          row.row === "dates"
            ? { should_change: true, value: row.endDate }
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
          owner: noteStdOwner(NamedEntityTag.CHAPTER, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/life-plan/chapters/${id}`);
      }

      case "archive": {
        await apiClient.lifePlan.chapterArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/chapters`);
      }

      case "remove": {
        await apiClient.lifePlan.chapterRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/life-plan/chapters`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Chapter() {
  const loaderData = useLoaderDataForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();
  const navigation = useNavigation();

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.chapter.archived;
  const rowAction = `/app/workspace/apps/life-plan/chapters/${loaderData.chapter.ref_id}`;
  const aspect = useInlineRow({
    action: rowAction,
    row: "aspect",
    saved: loaderData.chapter.aspect_ref_id as string,
    toFields: (value: string) => ({ aspect: value }),
  });
  // The start and the end are checked together, so they save together.
  const dates = useInlineRow({
    action: rowAction,
    row: "dates",
    saved: {
      startDate: loaderData.chapter.start_date as string,
      endDate: loaderData.chapter.end_date as string,
    },
    toFields: (value: { startDate: string; endDate: string }) => value,
  });

  return (
    <EntityPanel
      kind="leaflet"
      sectionsPanelId="life-plan-chapter"
      key={`chapter-${loaderData.chapter.ref_id}`}
      entityType={NamedEntityTag.CHAPTER}
      entityRefId={loaderData.chapter.ref_id}
      fakeKey={`chapters-${loaderData.chapter.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.chapter.archived}
      returnLocation="/app/workspace/apps/life-plan/chapters"
    >
      <GlobalError actionResult={actionData} />
      <StrataSection id="chapter-properties-section" fixed title="Properties">
        <Stack direction={isBigScreen ? "row" : "column"} spacing={1}>
          <Box sx={{ flexGrow: 3, minWidth: 0 }}>
            <InlineTextRow
              action={rowAction}
              row="name"
              field="name"
              label="Name"
              saved={loaderData.chapter.name}
              inputsEnabled={inputsEnabled}
              validate={needsText("A chapter needs a name")}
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
                NamedEntityTag.CHAPTER,
                loaderData.chapter.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="aspect" label="Aspect" row={aspect}>
          <FormControl fullWidth>
            <AspectSelect
              name="aspect"
              label="Aspect"
              inputsEnabled={inputsEnabled}
              disabled={false}
              allAspects={loaderData.allAspects}
              value={aspect.value}
              onChange={(value) => aspect.commit(value)}
            />
          </FormControl>
        </InlineRowField>

        <InlineRowField id="dates" label="Dates" row={dates}>
          <Stack spacing={1}>
            <FormControl fullWidth>
              <FormLabel id="startDate">Start Date</FormLabel>
              <PartialDateSelect
                maxAge={loaderData.lifePlan.max_age}
                name="startDate"
                initialDate={loaderData.chapter.start_date}
                inputsEnabled={inputsEnabled}
                allMilestones={loaderData.allMilestones}
                onChange={(startDate) =>
                  dates.commit(
                    { ...dates.value, startDate },
                    TYPING_SAVE_AFTER_MS,
                  )
                }
              />
            </FormControl>

            <FormControl fullWidth>
              <FormLabel id="endDate">End Date</FormLabel>
              <PartialDateSelect
                maxAge={loaderData.lifePlan.max_age}
                name="endDate"
                initialDate={loaderData.chapter.end_date}
                inputsEnabled={inputsEnabled}
                allMilestones={loaderData.allMilestones}
                onChange={(endDate) =>
                  dates.commit(
                    { ...dates.value, endDate },
                    TYPING_SAVE_AFTER_MS,
                  )
                }
              />
            </FormControl>
          </Stack>
        </InlineRowField>
      </StrataSection>

      <InitiativeLifePlanSection
        id="chapter-initiatives"
        place={{
          aspectRefId: loaderData.chapter.aspect_ref_id,
          chapterRefId: loaderData.chapter.ref_id,
        }}
        entries={loaderData.initiatives}
        inputsEnabled={inputsEnabled}
      />

      <StrataSection
        id="chapter-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="chapter-note"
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
  "/app/workspace/apps/life-plan/chapters",
  ParamsSchema,
  {
    notFound: (params) => `Could not find chapter with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading chapter with ID ${params.id}! Please try again!`,
  },
);

import type {
  AspectSummary,
  ChapterSummary,
  Contact,
  GoalSummary,
  InitiativeMeasureEntry,
  LifePlan,
  MilestoneSummary,
  Tag,
} from "@jupiter/webapi-client";
import { InitiativeMeasureRole, NamedEntityTag } from "@jupiter/webapi-client";
import { Typography } from "@mui/material";
import { useContext } from "react";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { InitiativeInlineEditor } from "#/core/apps/initiatives/component/inline-editor";
import { InitiativeStandingSection } from "#/core/apps/initiatives/component/standing-section";
import { initiativeRange } from "#/core/apps/initiatives/initiative-range";
import {
  INITIATIVE_ROWS_ON_THEIR_OWN,
  InitiativeRowFormSchema,
  initiativeRowUpdateArgs,
} from "#/core/apps/initiatives/inline-rows";
import { InitiativeMeasureList } from "#/core/apps/initiatives/sub/measure/component/measure-list";
import { InitiativeProgressLegend } from "#/core/apps/initiatives/sub/measure/component/progress-legend";
import { newMeasureLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { noErrorSomeData } from "#/core/infra/action-result";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "#/core/infra/component/layout/nested-outlet";
import { NestingAwareBlock } from "#/core/infra/component/layout/nesting-aware-block";
import {
  ActionSingle,
  NavSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { countSummary } from "#/core/infra/component/count-summary";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import {
  basicShouldRevalidate,
  isRowSavedOn,
} from "#/core/infra/should-revalidate";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";

const ParamsSchema = z.object({
  id: z.string(),
});

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({ intent: z.literal("create-note") }),
  z.object({ intent: z.literal("archive") }),
  z.object({ intent: z.literal("remove") }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "M", grow: true } satisfies StrataHandle,
  label: strataEntityLabel("Initiative"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [summaries, allTags, allContacts, result] = await Promise.all([
      apiClient.application.getSummaries({
        include_life_plan: true,
        include_aspects: true,
        include_chapters: true,
        include_goals: true,
        include_milestones: true,
      }),
      apiClient.tags.tagFind({ allow_archived: false }),
      apiClient.contacts.contactFind({ allow_archived: false }),
      apiClient.initiatives.initiativeLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      initiative: result.initiative,
      measures: result.measures as Array<InitiativeMeasureEntry>,
      tags: result.tags,
      contacts: result.contacts,
      location: result.location ?? null,
      note: result.note ?? null,
      owner: result.owner,
      lifePlan: (summaries.life_plan ?? null) as LifePlan | null,
      allAspects: (summaries.aspects ?? []) as Array<AspectSummary>,
      allChapters: (summaries.chapters ?? []) as Array<ChapterSummary>,
      allGoals: (summaries.goals ?? []) as Array<GoalSummary>,
      allMilestones: (summaries.milestones ?? []) as Array<MilestoneSummary>,
      allTags: allTags.tags as Array<Tag>,
      allContacts: allContacts.contacts as Array<Contact>,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // One row of the inline editor (ADR 0029): only its fields change, and the page
  // stays where it is.
  if (intent === "row") {
    try {
      const row = await parseForm(request, InitiativeRowFormSchema);
      const result = await apiClient.initiatives.initiativeUpdate(
        initiativeRowUpdateArgs(id, row),
      );
      return noErrorSomeData({ updated_initiative: result.updated_initiative });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "create-note": {
        await apiClient.notes.noteCreate({
          owner: noteStdOwner(NamedEntityTag.INITIATIVE, id),
          content: [],
        });
        return redirect(`/app/workspace/apps/initiatives/${id}`);
      }

      case "archive": {
        await apiClient.initiatives.initiativeArchive({ ref_id: id });
        return redirect(`/app/workspace/apps/initiatives`);
      }

      case "remove": {
        await apiClient.initiatives.initiativeRemove({ ref_id: id });
        return redirect(`/app/workspace/apps/initiatives`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// A row shows what it saved (ADR 0029), so most of them need nothing loaded again. The
// dates and the status also change how the outcomes and efforts are going.
export const shouldRevalidate: ShouldRevalidateFunction = (args) => {
  const row = args.formData?.get("row");
  if (
    isRowSavedOn(
      args,
      `/app/workspace/apps/initiatives/${args.currentParams.id}`,
    ) &&
    INITIATIVE_ROWS_ON_THEIR_OWN.includes(String(row))
  ) {
    return false;
  }
  return basicShouldRevalidate(args);
};

export default function InitiativeView() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const isBigScreen = useBigScreen();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const { initiative, measures, note } = loaderData;
  const path = `/app/workspace/apps/initiatives/${initiative.ref_id}`;
  const inputsEnabled = navigation.state === "idle" && !initiative.archived;

  // There is no room for both on a phone, and how it is going comes first there.
  const properties = (
    <InitiativeInlineEditor
      action={path}
      topLevelInfo={topLevelInfo}
      lifePlan={loaderData.lifePlan}
      allAspects={loaderData.allAspects}
      allChapters={loaderData.allChapters}
      allGoals={loaderData.allGoals}
      allMilestones={loaderData.allMilestones}
      allTags={loaderData.allTags}
      tags={loaderData.tags}
      allContacts={loaderData.allContacts}
      contacts={loaderData.contacts}
      location={loaderData.location}
      inputsEnabled={inputsEnabled}
      entityOwner={loaderData.owner}
      initiative={initiative}
    />
  );

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="initiative"
      key={`initiative-${initiative.ref_id}`}
      entityType={NamedEntityTag.INITIATIVE}
      entityRefId={initiative.ref_id}
      fakeKey={`initiative-${initiative.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={initiative.archived}
      returnLocation="/app/workspace/apps/initiatives"
    >
      <NestingAwareBlock>
        <GlobalError actionResult={actionData} />
        <InitiativeStandingSection
          action={path}
          initiative={initiative}
          measures={measures}
          today={topLevelInfo.today}
          inputsEnabled={inputsEnabled}
        />
        {isBigScreen && properties}

        {SECTIONS.map((section) => {
          const entries = measures.filter(
            (entry) => entry.measure.role === section.role,
          );
          return (
            <StrataSection
              key={section.role}
              id={section.id}
              bare
              items={entries.length}
              title={section.title}
              summary={countSummary(
                entries.length,
                section.one,
                section.title.toLowerCase(),
              )}
              actions={
                <SectionActions
                  id={`${section.id}-actions`}
                  topLevelInfo={topLevelInfo}
                  inputsEnabled={inputsEnabled}
                  actions={[
                    NavSingle({
                      text: `Add ${section.one}`,
                      link: newMeasureLocation(initiative.ref_id, section.role),
                    }),
                  ]}
                />
              }
            >
              {entries.length === 0 && (
                <Typography color="text.secondary">{section.hint}</Typography>
              )}
              <InitiativeMeasureList
                initiativeRefId={initiative.ref_id}
                range={initiativeRange(initiative)}
                entries={entries}
                today={topLevelInfo.today}
              />
            </StrataSection>
          );
        })}

        {measures.length > 0 && <InitiativeProgressLegend />}
        {!isBigScreen && properties}

        <StrataSection
          id="initiative-note"
          items={note ? 1 : 0}
          title="Note"
          summary={note ? "written" : "none yet"}
          actions={
            note !== null ? undefined : (
              <SectionActions
                id="initiative-note-actions"
                topLevelInfo={topLevelInfo}
                inputsEnabled={inputsEnabled}
                actions={[
                  ActionSingle({ text: "Create Note", value: "create-note" }),
                ]}
              />
            )
          }
        >
          {note && (
            <EntityNoteEditor
              initialNote={note}
              inputsEnabled={inputsEnabled}
            />
          )}
        </StrataSection>
      </NestingAwareBlock>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/initiatives",
  ParamsSchema,
  {
    notFound: (params) => `Could not find initiative #${params.id}!`,
    error: (params) =>
      `There was an error loading initiative #${params.id}! Please try again!`,
  },
);

// What it is for comes before what is done for it.
const SECTIONS = [
  {
    role: InitiativeMeasureRole.OUTCOME,
    id: "initiative-outcomes",
    title: "Outcomes",
    one: "outcome",
    hint: "What should be different by the end, such as a metric or a list that is done.",
  },
  {
    role: InitiativeMeasureRole.EFFORT,
    id: "initiative-efforts",
    title: "Efforts",
    one: "effort",
    hint: "What you do for it, such as habits, chores and big plans.",
  },
];

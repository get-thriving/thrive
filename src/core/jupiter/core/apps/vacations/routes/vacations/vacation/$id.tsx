import {
  Contact,
  NamedEntityTag,
  Tag,
  WorkspaceFeature,
} from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { noErrorNoData } from "#/core/infra/action-result";
import { isWorkspaceFeatureAvailable } from "#/core/workspaces/root";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { TimeEventFullDaysBlockStack } from "#/core/common/sub/time_events/sub/full_days_block/component/stack";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { StrataSection } from "#/core/infra/component/strata-section";
import { VacationEditor } from "#/core/apps/vacations/sub/vacation/component/editor";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import type { StrataHandle } from "#/core/infra/strata/strata-handle";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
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
  z.object({
    intent: z.literal("create-publish"),
    publishOwner: z.string(),
  }),
  z.object({
    intent: z.literal("activate-publish"),
    publishEntityRefId: z.string(),
  }),
  z.object({
    intent: z.literal("to-draft-publish"),
    publishEntityRefId: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Vacation"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [allTags, allContacts, result] = await Promise.all([
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
      apiClient.vacations.vacationLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      vacation: result.vacation,
      note: result.note,
      timeEventBlock: result.time_event_block,
      tags: result.tags,
      contacts: result.contacts,
      locations: result.locations,
      publishEntity: result.publish_entity ?? null,
      owner: result.owner,
      accessStatus: result.access_status ?? null,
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

  // A row stays on the page, which loads again, as its list shows it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.vacations.vacationUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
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
          owner: noteStdOwner(NamedEntityTag.VACATION, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/vacations/vacation/${id}`);
      }

      case "archive": {
        await apiClient.vacations.vacationArchive({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/vacations/vacation`);
      }

      case "remove": {
        await apiClient.vacations.vacationRemove({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/vacations/vacation`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(`/app/workspace/apps/vacations/vacation/${id}`);
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/vacations/vacation/${id}`);
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/vacations/vacation/${id}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Vacation() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.vacation.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  const timeEventBlockEntry = {
    time_event: loaderData.timeEventBlock,
    entry: {
      vacation: loaderData.vacation,
      time_event: loaderData.timeEventBlock,
    },
  };

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="vacation"
      key={`vacation-${loaderData.vacation.ref_id}`}
      entityType={NamedEntityTag.VACATION}
      entityRefId={loaderData.vacation.ref_id}
      fakeKey={`vacation-${loaderData.vacation.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.vacation.archived}
      returnLocation="/app/workspace/apps/vacations/vacation"
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <VacationEditor
        action={`/app/workspace/apps/vacations/vacation/${loaderData.vacation.ref_id}`}
        vacation={loaderData.vacation}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        locations={loaderData.locations}
        allTags={loaderData.allTags}
        allContacts={loaderData.allContacts}
        inputsEnabled={inputsEnabled}
      />

      <StrataSection
        id="vacation-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="vacation-create-note"
              topLevelInfo={topLevelInfo}
              inputsEnabled={inputsEnabled}
              actions={[
                ActionSingle({
                  id: "vacation-create-note",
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

      {isWorkspaceFeatureAvailable(
        topLevelInfo.workspace,
        WorkspaceFeature.SCHEDULE,
      ) && (
        <TimeEventFullDaysBlockStack
          topLevelInfo={topLevelInfo}
          inputsEnabled={inputsEnabled}
          title="Time Events"
          entries={[timeEventBlockEntry]}
        />
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/vacations/vacation",
  ParamsSchema,
  {
    notFound: (params) => `Could not find vacation #${params.id}!`,
    error: (params) =>
      `There was an error loading vacation #${params.id}! Please try again!`,
  },
);

import type { Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
import { Box, FormControl, Stack } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { useContext } from "react";

import { InInitiativesSection } from "#/core/apps/initiatives/sub/measure/component/in-initiatives-section";
import { loadInitiativesForSubject } from "#/core/apps/initiatives/sub/measure/load-for-subject.server";
import { noErrorNoData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "#/core/infra/component/inline-text-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { IconSelector } from "#/core/infra/component/icon-selector";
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
import { entityLinkStd } from "#/core/common/entity-link";
import { TagsEditor } from "#/core/common/sub/tags/component/tags-editor";
import { useBigScreen } from "#/core/infra/component/use-big-screen";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({
    row: z.literal("icon"),
    icon: z
      .string()
      .transform((s) => (s === "" ? undefined : s))
      .optional(),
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
  displayType: DisplayType.LEAF,
  label: "Details",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [response, allTags, initiatives] = await Promise.all([
      apiClient.smartLists.smartListLoad({
        ref_id: id,
        include_item_tags_and_notes: false,
        allow_archived: true,
        allow_archived_items: false,
        allow_archived_tags: false,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.application
        .getSummaries({ include_workspace: true })
        .then(({ workspace }) =>
          loadInitiativesForSubject(apiClient, workspace!, {
            tag: NamedEntityTag.SMART_LIST,
            refId: id,
          }),
        ),
    ]);

    return {
      smartList: response.smart_list,
      note: response.note,
      tags: response.tags as Array<Tag>,
      allTags: allTags.tags as Array<Tag>,
      owner: response.owner,
      accessStatus: response.access_status ?? null,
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
      await apiClient.smartLists.smartListUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        icon:
          row.row === "icon"
            ? { should_change: true, value: row.icon }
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
          owner: noteStdOwner(NamedEntityTag.SMART_LIST, id),
          content: [],
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}/details`);
      }

      case "archive": {
        await apiClient.smartLists.smartListArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}`);
      }

      case "remove": {
        await apiClient.smartLists.smartListRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/apps/smart-lists`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function SmartListDetails() {
  const { id } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const isBigScreen = useBigScreen();

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.smartList.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);
  const rowAction = `/app/workspace/apps/smart-lists/${loaderData.smartList.ref_id}/details`;
  const icon = useInlineRow({
    action: rowAction,
    row: "icon",
    saved: loaderData.smartList.icon ?? "",
    toFields: (value: string) => ({ icon: value }),
  });

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="smart-list"
      key={`smart-list-${id}/details`}
      entityType={NamedEntityTag.SMART_LIST}
      entityRefId={loaderData.smartList.ref_id}
      fakeKey={`smart-list-${id}/details`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.smartList.archived}
      returnLocation={`/app/workspace/apps/smart-lists/${id}`}
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <StrataSection
        id="smart-list-properties-section"
        fixed
        title="Properties"
      >
        <Stack
          direction={isBigScreen ? "row" : "column"}
          useFlexGap
          spacing={1}
        >
          <Box sx={{ flexGrow: 1, minWidth: 0, width: "100%" }}>
            <InlineTextRow
              action={rowAction}
              row="name"
              field="name"
              label="Name"
              saved={loaderData.smartList.name}
              inputsEnabled={inputsEnabled}
              validate={needsText("A smart list needs a name")}
            />
          </Box>

          <FormControl fullWidth sx={{ flexGrow: 1 }}>
            <TagsEditor
              name="tags_names"
              aloneOnLine={!isBigScreen}
              allTags={loaderData.allTags}
              defaultValue={loaderData.tags.map((t) => t.ref_id)}
              inputsEnabled={inputsEnabled}
              entityOwnerRefId={loaderData.owner?.ref_id}
              owner={entityLinkStd(
                NamedEntityTag.SMART_LIST,
                loaderData.smartList.ref_id,
              )}
            />
          </FormControl>
        </Stack>

        <InlineRowField id="icon" label="Icon" row={icon}>
          <IconSelector
            readOnly={!inputsEnabled}
            defaultIcon={loaderData.smartList.icon}
            onChange={(value) => icon.commit(value)}
          />
        </InlineRowField>
      </StrataSection>

      <InInitiativesSection
        id="smart-list-initiatives"
        subject={{
          tag: NamedEntityTag.SMART_LIST,
          refId: loaderData.smartList.ref_id,
        }}
        entries={loaderData.initiatives}
        canAdd={!loaderData.smartList.archived}
      />

      <StrataSection
        id="smart-list-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="smart-list-note"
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
  (params) => `/app/workspace/apps/smart-lists/${params.id}`,
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find smart list details for #${params.id}!`,
    error: (params) =>
      `There was an error loading smart list details for #${params.id}! Please try again!`,
  },
);

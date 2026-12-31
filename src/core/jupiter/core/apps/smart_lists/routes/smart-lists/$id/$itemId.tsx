import type { Contact, Tag } from "@jupiter/webapi-client";
import { NamedEntityTag } from "@jupiter/webapi-client";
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

import { noErrorNoData } from "#/core/infra/action-result";
import { EntityNoteEditor } from "#/core/infra/component/entity-note-editor";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { StrataSection } from "#/core/infra/component/strata-section";
import {
  ActionSingle,
  SectionActions,
} from "#/core/infra/component/section-actions";
import { SmartListItemEditor } from "#/core/apps/smart_lists/sub/item/component/editor";
import { noteStdOwner } from "#/core/common/sub/notes/note-std-owner";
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
  itemId: z.string(),
});

// Each row of the inline editor (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("is-done"), isDone: z.enum(["true", "false"]) }),
  z.object({
    row: z.literal("url"),
    url: z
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
  label: strataEntityLabel("Item"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { itemId } = parseParams(params, ParamsSchema);

  try {
    const [result, allTags, allContacts] = await Promise.all([
      apiClient.smartLists.smartListItemLoad({
        ref_id: itemId,
        allow_archived: true,
      }),
      apiClient.tags.tagFind({
        allow_archived: false,
      }),
      apiClient.contacts.contactFind({
        allow_archived: false,
      }),
    ]);

    return {
      item: result.item,
      genericTags: result.generic_tags as Array<Tag>,
      contacts: result.contacts,
      location: result.location ?? null,
      allTags: allTags.tags as Array<Tag>,
      allContacts: allContacts.contacts as Array<Contact>,
      note: result.note,
      publishEntity: result.publish_entity ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id, itemId } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its list shows it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.smartLists.smartListItemUpdate({
        ref_id: itemId,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        is_done:
          row.row === "is-done"
            ? { should_change: true, value: row.isDone === "true" }
            : { should_change: false },
        url:
          row.row === "url"
            ? { should_change: true, value: row.url }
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
          owner: noteStdOwner(NamedEntityTag.SMART_LIST_ITEM, itemId),
          content: [],
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}/${itemId}`);
      }

      case "archive": {
        await apiClient.smartLists.smartListItemArchive({
          ref_id: itemId,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}`);
      }

      case "remove": {
        await apiClient.smartLists.smartListItemRemove({
          ref_id: itemId,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}`);
      }

      case "create-publish": {
        await apiClient.publish.publishEntityCreate({
          owner: form.publishOwner,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}/${itemId}`);
      }

      case "activate-publish": {
        await apiClient.publish.publishEntityActivate({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}/${itemId}`);
      }

      case "to-draft-publish": {
        await apiClient.publish.publishEntityToDraft({
          ref_id: form.publishEntityRefId,
        });

        return redirect(`/app/workspace/apps/smart-lists/${id}/${itemId}`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function SmartListItem() {
  const { id } = useParams();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" && !loaderData.item.archived;

  return (
    <EntityPanel
      kind="leaf"
      sectionsPanelId="smart-list-item"
      key={`smart-list-${id}/item-${loaderData.item.ref_id}`}
      entityType={NamedEntityTag.SMART_LIST_ITEM}
      entityRefId={loaderData.item.ref_id}
      fakeKey={`smart-list-${id}/item-${loaderData.item.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.item.archived}
      returnLocation={`/app/workspace/apps/smart-lists/${id}`}
      publishable
      publishEntity={loaderData.publishEntity ?? undefined}
    >
      <GlobalError actionResult={actionData} />
      <SmartListItemEditor
        action={`/app/workspace/apps/smart-lists/${loaderData.item.smart_list_ref_id}/${loaderData.item.ref_id}`}
        item={loaderData.item}
        genericTags={loaderData.genericTags}
        contacts={loaderData.contacts}
        location={loaderData.location}
        allTags={loaderData.allTags}
        allContacts={loaderData.allContacts}
        inputsEnabled={inputsEnabled}
      />

      <StrataSection
        id="smart-list-item-note-section"
        items={loaderData.note ? 1 : 0}
        title="Note"
        actions={
          loaderData.note !== null ? undefined : (
            <SectionActions
              id="smart-list-item-note"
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
  "/app/workspace/apps/smart-lists",
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find item ${params.itemId} in smart list ${params.id}!`,
    error: (params) =>
      `There was an error loading item ${params.itemId} in smart list ${params.id}! Please try again!`,
  },
);

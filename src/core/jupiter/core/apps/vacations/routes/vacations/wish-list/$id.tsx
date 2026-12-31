import { Contact, NamedEntityTag, Tag } from "@jupiter/webapi-client";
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
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { TravelWishEditor } from "#/core/apps/vacations/sub/travel_wish/component/editor";
import { accessStatusAllowsWriterOrAbove } from "#/core/common/sub/access/access-level";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "#/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "#/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "#/core/infra/should-revalidate";
import { getLoggedInApiClient } from "#/core/infra/api-clients.server";
import { strataEntityLabel } from "#/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

// The one row of the inline editor (ADR 0029).
const RowFormSchema = z.object({ row: z.literal("name"), name: z.string() });

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("archive"),
  }),
  z.object({
    intent: z.literal("remove"),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Travel wish"),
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
      apiClient.vacations.travelWishLoad({
        ref_id: id,
        allow_archived: true,
      }),
    ]);

    return {
      travelWish: result.travel_wish,
      tags: result.tags,
      contacts: result.contacts,
      locations: result.locations,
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
      await apiClient.vacations.travelWishUpdate({
        ref_id: id,
        name: { should_change: true, value: row.name },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.vacations.travelWishArchive({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/vacations/wish-list`);
      }

      case "remove": {
        await apiClient.vacations.travelWishRemove({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/vacations/wish-list`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TravelWish() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled =
    navigation.state === "idle" &&
    !loaderData.travelWish.archived &&
    accessStatusAllowsWriterOrAbove(loaderData.accessStatus);

  return (
    <EntityPanel
      kind="leaf"
      key={`travel-wish-${loaderData.travelWish.ref_id}`}
      entityType={NamedEntityTag.TRAVEL_WISH}
      entityRefId={loaderData.travelWish.ref_id}
      fakeKey={`travel-wish-${loaderData.travelWish.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.travelWish.archived}
      returnLocation="/app/workspace/apps/vacations/wish-list"
      accessable
      accessOwner={loaderData.owner}
      accessStatus={loaderData.accessStatus}
    >
      <GlobalError actionResult={actionData} />
      <TravelWishEditor
        action={`/app/workspace/apps/vacations/wish-list/${loaderData.travelWish.ref_id}`}
        travelWish={loaderData.travelWish}
        tags={loaderData.tags}
        contacts={loaderData.contacts}
        locations={loaderData.locations}
        allTags={loaderData.allTags}
        allContacts={loaderData.allContacts}
        inputsEnabled={inputsEnabled}
        topLevelInfo={topLevelInfo}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/vacations/wish-list",
  ParamsSchema,
  {
    notFound: (params) => `Could not find travel wish #${params.id}!`,
    error: (params) =>
      `There was an error loading travel wish #${params.id}! Please try again!`,
  },
);

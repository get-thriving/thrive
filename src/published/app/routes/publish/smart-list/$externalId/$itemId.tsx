import { NamedEntityTag } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  MetaFunction,
  ShouldRevalidateFunction,
} from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { ignoringSectionFilterChanges } from "@jupiter/core/infra/section-filters";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedSmartListItemView } from "~/rendering/published-smart-list-item";

const ParamsSchema = z.object({
  externalId: z.string(),
  itemId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId, itemId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result =
      await apiClient.smartLists.smartListItemLoadPublicFromSmartList({
        external_id: externalId,
        ref_id: itemId,
      });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.SMART_LIST_ITEM,
        name: result.item.name,
        note: result.note,
        dateModified: result.item.last_modified_time,
      }),
      externalId,
      item: result.item,
      genericTags: result.generic_tags ?? [],
      contacts: result.contacts ?? [],
      location: result.location ?? null,
      note: result.note ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

// The filters of the page this opens over are no reason to load it again.
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({ defaultShouldRevalidate }) => defaultShouldRevalidate,
  );

export default function PublishedSmartListItemFromList() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaflet"
      key={`published-smart-list-loaderData.item-${loaderData.item.ref_id}`}
      fakeKey={`published-smart-list-loaderData.item-${loaderData.item.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      returnLocation={`/smart-list/${loaderData.externalId}`}
    >
      <PublishedSmartListItemView
        item={loaderData.item}
        genericTags={loaderData.genericTags}
        contacts={loaderData.contacts}
        location={loaderData.location}
        note={loaderData.note}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/smart-list/${params.externalId}`,
  ParamsSchema,
  {
    notFound: (params) =>
      `Could not find smart list item ${params.itemId} in published smart list ${params.externalId}!`,
    error: (params) =>
      `There was an error loading smart list item ${params.itemId}! Please try again!`,
  },
);

import { NamedEntityTag } from "@jupiter/webapi-client";
import type { LoaderFunctionArgs, MetaFunction } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";
import { PublishedSmartListItemView } from "~/rendering/published-smart-list-item";

const ParamsSchema = z.object({
  externalId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result = await apiClient.smartLists.smartListItemLoadPublic({
      external_id: externalId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.SMART_LIST_ITEM,
        name: result.item.name,
        note: result.note,
        dateModified: result.item.last_modified_time,
      }),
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

export default function PublishedSmartListItem() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`published-smart-list-loaderData.item-${loaderData.item.ref_id}`}
      fakeKey={`published-smart-list-loaderData.item-${loaderData.item.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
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

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) =>
    `Could not find published smart list item ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published smart list item ${params.externalId}! Please try again!`,
});

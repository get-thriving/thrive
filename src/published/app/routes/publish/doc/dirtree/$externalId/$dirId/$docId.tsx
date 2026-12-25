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
import { PublishedDocView } from "~/rendering/published-doc";

const ParamsSchema = z.object({
  externalId: z.string(),
  dirId: z.string(),
  docId: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAFLET,
};

export async function loader({ request, url, params }: LoaderFunctionArgs) {
  try {
    const { externalId, dirId, docId } = parseParams(params, ParamsSchema);
    const apiClient = await getGuestApiClient(request);

    const result = await apiClient.docs.docLoadPublicFromDir({
      external_id: externalId,
      dir_ref_id: dirId,
      ref_id: docId,
    });

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.DOC,
        name: result.doc.name,
        note: result.note,
        dateModified: result.doc.last_modified_time,
      }),
      externalId,
      dirId,
      doc: result.doc,
      note: result.note,
      tags: result.tags ?? [],
      location: result.location ?? null,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

export default function PublishedDocFromDir() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="leaflet"
      key={`published-loaderData.doc-${loaderData.doc.ref_id}`}
      fakeKey={`published-loaderData.doc-${loaderData.doc.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      returnLocation={`/loaderData.doc/dirtree/${loaderData.externalId}/${loaderData.dirId}`}
    >
      <PublishedDocView
        doc={loaderData.doc}
        note={loaderData.note}
        tags={loaderData.tags}
        location={loaderData.location}
      />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  (params) => `/doc/dirtree/${params.externalId}/${params.dirId}`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find published doc ${params.docId}!`,
    error: (params) =>
      `There was an error loading published doc ${params.docId}! Please try again!`,
  },
);

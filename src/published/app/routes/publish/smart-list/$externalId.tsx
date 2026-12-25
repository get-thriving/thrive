import type { Contact, Tag } from "@jupiter/webapi-client";
import { DocsHelpSubject, NamedEntityTag } from "@jupiter/webapi-client";
import type {
  LoaderFunctionArgs,
  MetaFunction,
  ShouldRevalidateFunction,
} from "react-router";
import { Outlet } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { SmartListItemStack } from "@jupiter/core/apps/smart_lists/sub/item/component/stack";
import { smartListItemsWith } from "@jupiter/core/apps/smart_lists/sub/item/shown";
import { parseParams } from "zodix";
import { EntityNoNothingCard } from "@jupiter/core/infra/component/entity-no-nothing-card";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestingAwareBlock } from "@jupiter/core/infra/component/layout/nesting-aware-block";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  FilterManyOptions,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { useSectionFilters } from "@jupiter/core/infra/component/use-section-filter";
import {
  sectionFilterBoolean,
  ignoringSectionFilterChanges,
} from "@jupiter/core/infra/section-filters";

import {
  buildPublishedPageMeta,
  metaDescriptorsForPublishedPage,
} from "~/rendering/published-meta";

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

    const response = await apiClient.smartLists.smartListLoadPublic({
      external_id: externalId,
      include_item_tags_and_notes: true,
    });

    const genericTagsByItemRefId: { [key: string]: Array<Tag> } =
      response.smart_list_item_generic_tags ?? {};
    const contactsByItemRefId: { [key: string]: Array<Contact> } =
      response.smart_list_item_contacts ?? {};

    const allItemTags = Object.values(genericTagsByItemRefId)
      .flat()
      .filter(
        (tag, index, tags) =>
          tags.findIndex((other) => other.ref_id === tag.ref_id) === index,
      );
    const allContacts = Object.values(contactsByItemRefId)
      .flat()
      .filter(
        (contact, index, contacts) =>
          contacts.findIndex((other) => other.ref_id === contact.ref_id) ===
          index,
      );

    return {
      pageMeta: buildPublishedPageMeta({
        url,
        entityType: NamedEntityTag.SMART_LIST,
        name: response.smart_list.name,
        summary: `${response.smart_list_items.length} items`,
        dateModified: response.smart_list.last_modified_time,
        ogType: "website",
      }),
      externalId,
      smartList: response.smart_list,
      smartListItems: response.smart_list_items,
      allItemTags,
      allContacts,
      genericTagsByItemRefId,
      contactsByItemRefId,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const meta: MetaFunction<typeof loader> = ({ loaderData }) =>
  metaDescriptorsForPublishedPage(loaderData?.pageMeta);

// Single fetch only skips a loader on navigation when the route says it may be
// skipped, so keep the default (don't refetch this parent when only a child
// param changed).
export const shouldRevalidate: ShouldRevalidateFunction =
  ignoringSectionFilterChanges(
    ({ defaultShouldRevalidate }) => defaultShouldRevalidate,
  );

const PANEL_ID = "published-smart-list";

const FILTERS = z.object({
  done: z.array(sectionFilterBoolean).default([]),
  tags: z.array(z.string()).default([]),
  contacts: z.array(z.string()).default([]),
});

export default function PublishedSmartList() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const topLevelInfo = useContext(TopLevelInfoContext);

  const [
    {
      done: selectedDoneness,
      tags: selectedTagsRefId,
      contacts: selectedContactsRefId,
    },
    setFilters,
  ] = useSectionFilters(PANEL_ID, FILTERS);

  const filteredSmartListItems = smartListItemsWith(
    loaderData.smartListItems,
    loaderData,
    {
      done: selectedDoneness,
      tags: selectedTagsRefId,
      contacts: selectedContactsRefId,
    },
  );

  return (
    <EntityPanel
      kind="leaf"
      key={`published-smart-list-${loaderData.smartList.ref_id}`}
      fakeKey={`published-smart-list-${loaderData.smartList.ref_id}`}
      inputsEnabled={false}
      entityNotEditable={true}
      disabled={true}
    >
      <NestingAwareBlock>
        <SectionCard
          title={loaderData.smartList.name}
          actions={
            <SectionActions
              id="published-smart-list-items"
              topLevelInfo={topLevelInfo}
              inputsEnabled={false}
              actions={[
                FilterManyOptions(
                  "Done",
                  [
                    { value: true, text: "Is done" },
                    { value: false, text: "Is not done" },
                  ],
                  selectedDoneness,
                  (done) => setFilters({ done }),
                ),
                FilterManyOptions(
                  "Tags",
                  loaderData.allItemTags.map((tag) => ({
                    value: tag.ref_id,
                    text: tag.name,
                  })),
                  selectedTagsRefId,
                  (tags) => setFilters({ tags }),
                ),
                FilterManyOptions(
                  "Contacts",
                  loaderData.allContacts.map((contact) => ({
                    value: contact.ref_id,
                    text: contact.name,
                  })),
                  selectedContactsRefId,
                  (contacts) => setFilters({ contacts }),
                ),
              ]}
            />
          }
        >
          {filteredSmartListItems.length === 0 && (
            <EntityNoNothingCard
              title="Nothing To Show"
              message="There are no items to show with the current filters."
              helpSubject={DocsHelpSubject.SMART_LISTS}
            />
          )}

          <SmartListItemStack
            items={filteredSmartListItems}
            linkOf={(item) =>
              `/smart-list/${loaderData.externalId}/${item.ref_id}`
            }
            genericTagsByItemRefId={loaderData.genericTagsByItemRefId}
            contactsByItemRefId={loaderData.contactsByItemRefId}
          />
        </SectionCard>
      </NestingAwareBlock>

      <Outlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary("/", ParamsSchema, {
  notFound: (params) =>
    `Could not find published smart list ${params.externalId}!`,
  error: (params) =>
    `There was an error loading published smart list ${params.externalId}! Please try again!`,
});

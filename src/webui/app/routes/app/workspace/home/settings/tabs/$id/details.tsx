import { NamedEntityTag } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { InlineRowField } from "@jupiter/core/infra/component/inline-row";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { useInlineRow } from "@jupiter/core/infra/component/use-inline-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { IconSelector } from "@jupiter/core/infra/component/icon-selector";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({
  id: z.string(),
});

// Each row of the inline editor (ADR 0029). An icon cleared is "".
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({ row: z.literal("name"), name: z.string() }),
  z.object({ row: z.literal("icon"), icon: z.string() }),
]);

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
  label: "Details",
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.home.homeTabLoad({
      ref_id: id,
      allow_archived: true,
    });

    return result;
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as the tab list shows it.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.home.homeTabUpdate({
        ref_id: id,
        name:
          row.row === "name"
            ? { should_change: true, value: row.name }
            : { should_change: false },
        icon:
          row.row === "icon"
            ? { should_change: true, value: row.icon === "" ? null : row.icon }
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
      case "archive":
        await apiClient.home.homeTabArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/home/settings/tabs/${id}`);

      case "remove":
        await apiClient.home.homeTabRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/home/settings`);
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function HomeTabDetails() {
  const navigation = useNavigation();
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const inputsEnabled = navigation.state === "idle";
  const rowAction = `/app/workspace/home/settings/tabs/${loaderData.tab.ref_id}/details`;

  const icon = useInlineRow({
    action: rowAction,
    row: "icon",
    saved: loaderData.tab.icon ?? "",
    toFields: (value: string) => ({ icon: value }),
  });

  return (
    <EntityPanel
      kind="leaf"
      key={`home-tab-details-${loaderData.tab.ref_id}`}
      entityType={NamedEntityTag.HOME_TAB}
      entityRefId={loaderData.tab.ref_id}
      fakeKey={`home-tab-details-${loaderData.tab.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={loaderData.tab.archived}
      returnLocation={`/app/workspace/home/settings/tabs/${loaderData.tab.ref_id}`}
    >
      <GlobalError actionResult={actionData} />
      <SectionCard id="home-tab-details" title="Tab Details">
        <InlineTextRow
          action={rowAction}
          row="name"
          field="name"
          label="Name"
          saved={loaderData.tab.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A tab needs a name")}
        />

        <InlineRowField id="icon" label="Icon" row={icon}>
          <IconSelector
            readOnly={!inputsEnabled}
            defaultIcon={loaderData.tab.icon}
            onChange={(value) => icon.commit(value)}
          />
        </InlineRowField>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/home/settings",
  ParamsSchema,
  {
    notFound: (params) => `Could not find tab #${params.id}!`,
    error: (params) =>
      `There was an error loading tab #${params.id}! Please try again!`,
  },
);

import type { Tag } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirect,
  useActionData,
  useLoaderData,
  useNavigation,
} from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";

const ParamsSchema = z.object({
  id: z.string(),
});

// Its one row, the name (ADR 0029).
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
  label: strataEntityLabel("Tag"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.tags.tagLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      tag: result.tag as Tag,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  // A row stays on the page, which loads again, as its title shows the name.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.tags.tagUpdate({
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
        await apiClient.tags.tagArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/tags`);
      }

      case "remove": {
        await apiClient.tags.tagRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/tags`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function TagDetail() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const tag = loaderData.tag;

  return (
    <EntityPanel
      kind="leaf"
      key={`core/tags/${tag.ref_id}`}
      fakeKey={`core/tags/${tag.ref_id}`}
      returnLocation="/app/workspace/core/tags"
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
      entityArchived={tag.archived}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard title={`Tag #${tag.name}`}>
        <InlineTextRow
          action={`/app/workspace/core/tags/${tag.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={tag.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A tag needs a name")}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/core/tags`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find tag #${params.id}!`,
    error: (params) =>
      `There was an error loading tag #${params.id}! Please try again!`,
  },
);

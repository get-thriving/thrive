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
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("MCP key"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.mcpKey.mCpKeyLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      mcpKey: result.mcp_key,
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
      await apiClient.mcpKey.mCpKeyUpdate({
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
        await apiClient.mcpKey.mCpKeyArchive({ ref_id: id });

        return redirect(`/app/workspace/access`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function McpKeyEdit() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const mcpKey = loaderData.mcpKey;

  return (
    <EntityPanel
      kind="leaf"
      key={`access/mcp-keys/${mcpKey.ref_id}`}
      fakeKey={`access/mcp-keys/${mcpKey.ref_id}`}
      returnLocation="/app/workspace/access"
      inputsEnabled={inputsEnabled}
      showArchiveButton
      entityArchived={mcpKey.archived}
    >
      <SectionCard title={`MCP Key: ${mcpKey.name}`}>
        <GlobalError actionResult={actionData} />

        <InlineTextRow
          action={`/app/workspace/access/mcp-keys/${mcpKey.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={mcpKey.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("An MCP key needs a name")}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/access",
  ParamsSchema,
  {
    notFound: (params) => `Could not find MCP key ${params.id}!`,
    error: () => `There was an error loading the MCP key! Please try again!`,
  },
);

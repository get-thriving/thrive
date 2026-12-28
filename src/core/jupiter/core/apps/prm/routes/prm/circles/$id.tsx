import { NamedEntityTag } from "@jupiter/webapi-client";
import { OutlinedInput } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";

import { noErrorSomeData } from "#/core/infra/action-result";
import { InlineRowField } from "#/core/infra/component/inline-row";
import { useInlineRow } from "#/core/infra/component/use-inline-row";
import { makeLeafErrorBoundary } from "#/core/infra/component/error-boundary";
import { GlobalError } from "#/core/infra/component/errors";
import { EntityPanel } from "#/core/infra/component/layout/entity-panel";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { StrataSection } from "#/core/infra/component/strata-section";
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
});

// Its one row, the name (ADR 0029): a circle makes no tasks, so nothing
// waits for a sync.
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
  strata: { size: "M" } satisfies StrataHandle,
  label: strataEntityLabel("Circle"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.prm.circleLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      circle: result.circle,
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      const result = await apiClient.prm.circleUpdate({
        ref_id: id,
        name: { should_change: true, value: row.name },
      });
      return noErrorSomeData({ updated_circle: result.updated_circle });
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "archive": {
        await apiClient.prm.circleArchive({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/prm/circles`);
      }

      case "remove": {
        await apiClient.prm.circleRemove({
          ref_id: id,
        });
        return redirect(`/app/workspace/apps/prm/circles`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

// The row already shows what it saved, so it is not loaded again after.
export const shouldRevalidate: ShouldRevalidateFunction = (args) =>
  args.formData?.get("intent") === "row"
    ? false
    : standardShouldRevalidate(args);

export default function Circle() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const circle = loaderData.circle;
  const inputsEnabled = navigation.state === "idle" && !circle.archived;
  const name = useInlineRow({
    action: `/app/workspace/apps/prm/circles/${circle.ref_id}`,
    row: "name",
    saved: circle.name as string,
    toFields: (value: string) => ({ name: value }),
    validate: (value: string) =>
      value.trim() === "" ? "A circle needs a name" : null,
  });

  return (
    <EntityPanel
      kind="leaf"
      key={`circle-${circle.ref_id}`}
      entityType={NamedEntityTag.CIRCLE}
      entityRefId={circle.ref_id}
      fakeKey={`circle-${circle.ref_id}`}
      showArchiveAndRemoveButton
      inputsEnabled={inputsEnabled}
      entityArchived={circle.archived}
      returnLocation="/app/workspace/apps/prm/circles"
    >
      <GlobalError actionResult={actionData} />
      <StrataSection id="circle-properties-section" fixed title="Properties">
        <InlineRowField id="name" label="Name" row={name}>
          <OutlinedInput
            id="name-input"
            name="name"
            inputProps={{ "aria-label": "Name" }}
            fullWidth
            disabled={!inputsEnabled}
            value={name.value}
            onChange={(e) => name.edit(e.target.value)}
            onBlur={() => name.commit()}
            onKeyDown={(e) => {
              if (e.key === "Enter") {
                e.preventDefault();
                name.commit();
              }
            }}
          />
        </InlineRowField>
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/apps/prm/circles",
  ParamsSchema,
  {
    notFound: (params) => `Could not find circle with ID ${params.id}!`,
    error: (params) =>
      `There was an error loading circle with ID ${params.id}! Please try again!`,
  },
);

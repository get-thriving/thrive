import type { Contact } from "@jupiter/webapi-client";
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
  label: strataEntityLabel("Contact"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.contacts.contactLoad({
      ref_id: id,
      allow_archived: true,
    });

    return {
      contact: result.contact as Contact,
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
      await apiClient.contacts.contactUpdate({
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
        await apiClient.contacts.contactArchive({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/contacts`);
      }

      case "remove": {
        await apiClient.contacts.contactRemove({
          ref_id: id,
        });

        return redirect(`/app/workspace/core/contacts`);
      }
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function ContactDetail() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const contact = loaderData.contact;

  return (
    <EntityPanel
      kind="leaf"
      key={`core/contacts/${contact.ref_id}`}
      fakeKey={`core/contacts/${contact.ref_id}`}
      returnLocation="/app/workspace/core/contacts"
      inputsEnabled={inputsEnabled}
      showArchiveAndRemoveButton
      entityArchived={contact.archived}
    >
      <GlobalError actionResult={actionData} />

      <SectionCard title={`Contact ${contact.name}`}>
        <InlineTextRow
          action={`/app/workspace/core/contacts/${contact.ref_id}`}
          row="name"
          field="name"
          label="Name"
          saved={contact.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A contact needs a name")}
        />
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  `/app/workspace/core/contacts`,
  ParamsSchema,
  {
    notFound: (params) => `Could not find contact #${params.id}!`,
    error: (params) =>
      `There was an error loading contact #${params.id}! Please try again!`,
  },
);

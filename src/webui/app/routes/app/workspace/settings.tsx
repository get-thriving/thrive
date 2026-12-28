import { WorkspaceFeature } from "@jupiter/webapi-client";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirectDocument, useActionData, useNavigation } from "react-router";
import { Typography } from "@mui/material";
import { useContext } from "react";
import { z } from "zod";
import { parseForm } from "zodix";
import { WorkspaceAppsPicker } from "@jupiter/core/workspaces/component/apps-picker";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { DocsPageLink } from "@jupiter/core/infra/component/docs-page-link";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import {
  SectionActions,
  ActionSingle,
} from "@jupiter/core/infra/component/section-actions";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

// The one row of the inline editor (ADR 0029). The apps keep their button:
// changing them loads the whole app again.
const RowFormSchema = z.object({ row: z.literal("name"), name: z.string() });

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("change-feature-flags"),
    // A form posts a field once for one value and not at all for none.
    featureFlags: z
      .nativeEnum(WorkspaceFeature)
      .optional()
      .or(z.array(z.nativeEnum(WorkspaceFeature)))
      .transform((v) => (v ? (Array.isArray(v) ? v : [v]) : [])),
  }),
]);

export const handle = {
  displayType: DisplayType.TRUNK,
  label: "Settings",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const result = await apiClient.workspaces.workspaceLoad({});

  return {
    workspace: result.workspace,
  };
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const intent = (await request.clone().formData()).get("intent");

  // The name shows nowhere else, so the row stays on the page.
  if (intent === "row") {
    try {
      const row = await parseForm(request, RowFormSchema);
      await apiClient.workspaces.workspaceUpdate({
        name: { should_change: true, value: row.name },
      });
      return noErrorNoData();
    } catch (error) {
      return handleActionApiError(error);
    }
  }

  const form = await parseForm(request, UpdateFormSchema);

  // We do a hard redirect for the other actions here, because changing these
  // vary basic properties of the properties, most assuredly will
  // modify topLevelInfo which will need to invalidate all the
  // routes. Since there's some caching over there, we take this
  // simple approach.

  try {
    switch (form.intent) {
      case "change-feature-flags": {
        await apiClient.workspaces.workspaceChangeFeatureFlags({
          feature_flags: form.featureFlags,
        });

        return redirectDocument(`/app/workspace/settings`);
      }
    }
  } catch (error) {
    return handleActionApiError(error, form.intent);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Settings() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();

  const topLevelInfo = useContext(TopLevelInfoContext);

  const inputsEnabled = navigation.state === "idle";

  return (
    <EntityPanel
      kind="trunk"
      sectionsPanelId="settings"
      title="Settings"
      key="settings"
      returnLocation="/app/workspace"
    >
      <StrataSection id="general-section" fixed title="General">
        <InlineTextRow
          action="/app/workspace/settings"
          row="name"
          field="name"
          label="Name"
          saved={loaderData.workspace.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A workspace needs a name")}
        />
      </StrataSection>

      <StrataSection
        id="apps-section"
        title="Apps"
        actions={
          <SectionActions
            id="apps-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Change Apps",
                value: "change-feature-flags",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <GlobalError intent="change-feature-flags" actionResult={actionData} />
        <Typography>
          Pick the apps you want to use. Nothing is lost when you turn one off.
          Not sure what they are? Read about{" "}
          <DocsPageLink page="concepts/apps">what each app does</DocsPageLink>.
        </Typography>
        <WorkspaceAppsPicker
          name="featureFlags"
          inputsEnabled={inputsEnabled}
          featureFlagsControls={topLevelInfo.workspaceFeatureFlagControls}
          defaultFeatureFlags={loaderData.workspace.feature_flags}
        />
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error updating the workspace! Please try again!`,
});

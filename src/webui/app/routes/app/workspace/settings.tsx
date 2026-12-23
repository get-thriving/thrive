import { WorkspaceFeature } from "@jupiter/webapi-client";
import { FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirectDocument, useActionData, useNavigation } from "react-router";
import { useContext } from "react";
import { z } from "zod";
import { parseForm } from "zodix";
import { WorkspaceFeatureFlagsEditor } from "@jupiter/core/workspaces/component/feature-flags-editor";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import {
  SectionActions,
  ActionSingle,
} from "@jupiter/core/infra/component/section-actions";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("update"),
    name: z.string(),
  }),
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
  const form = await parseForm(request, UpdateFormSchema);

  // We do a hard redirect for all actions here, because changing these
  // vary basic properties of the properties, most assuredly will
  // modify topLevelInfo which will need to invalidate all the
  // routes. Since there's some caching over there, we take this
  // simple approach.

  try {
    switch (form.intent) {
      case "update": {
        await apiClient.workspaces.workspaceUpdate({
          name: {
            should_change: true,
            value: form.name,
          },
        });

        return redirectDocument(`/app/workspace/settings`);
      }

      case "change-feature-flags": {
        await apiClient.workspaces.workspaceChangeFeatureFlags({
          feature_flags: form.featureFlags,
        });

        return redirectDocument(`/app/workspace/settings`);
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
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

  const globalProperties = useContext(GlobalPropertiesContext);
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
      <StrataSection
        id="general-section"
        fixed
        title="General"
        actions={
          <SectionActions
            id="general-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Save",
                value: "update",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <GlobalError intent="update" actionResult={actionData} />
        <FormControl fullWidth>
          <InputLabel htmlFor="name-input" id="name">
            Name
          </InputLabel>
          <OutlinedInput
            id="name-input"
            label="Name"
            name="name"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={loaderData.workspace.name}
          />
          <FieldError actionResult={actionData} fieldName="/name" />
        </FormControl>
      </StrataSection>

      <StrataSection
        id="feature-flags-section"
        title="Feature Flags"
        actions={
          <SectionActions
            id="feature-flags-actions"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Change Feature Flags",
                value: "change-feature-flags",
                highlight: true,
              }),
            ]}
          />
        }
      >
        <GlobalError intent="change-feature-flags" actionResult={actionData} />
        <WorkspaceFeatureFlagsEditor
          name="featureFlags"
          inputsEnabled={inputsEnabled}
          featureFlagsControls={topLevelInfo.workspaceFeatureFlagControls}
          defaultFeatureFlags={loaderData.workspace.feature_flags}
          hosting={globalProperties.hosting}
        />
      </StrataSection>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error updating the workspace! Please try again!`,
});

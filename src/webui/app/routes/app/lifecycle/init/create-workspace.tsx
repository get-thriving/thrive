import { DocsHelpSubject, WorkspaceFeature } from "@jupiter/webapi-client";
import { Box, FormControl, Stack, Typography } from "@mui/material";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import {
  redirect,
  redirectDocument,
  useActionData,
  useLoaderData,
  useNavigation,
} from "react-router";
import { useEffect, useMemo, useState } from "react";
import { z } from "zod";
import { parseForm } from "zodix";
import { BirthYearSelect } from "#/core/common/component/birth-year-select";
import { CommunityLink } from "@jupiter/core/infra/component/community-link";
import { DocsHelp } from "@jupiter/core/infra/component/docs-help";
import { DocsPageLink } from "@jupiter/core/infra/component/docs-page-link";
import { WorkspaceAppsPicker } from "@jupiter/core/workspaces/component/apps-picker";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { LifecyclePanel } from "@jupiter/core/infra/component/layout/lifecycle-panel";
import { StandaloneContainer } from "@jupiter/core/infra/component/layout/standalone-container";
import { SmartAppBar } from "@jupiter/core/infra/component/smart-appbar";
import { Logo } from "@jupiter/core/infra/component/logo";
import { Title } from "@jupiter/core/infra/component/title";
import { IntentInterceptorProvider } from "@jupiter/core/infra/component/intent-interceptor";
import {
  ActionSingle,
  ButtonSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { BirthdaySelect } from "#/core/common/component/birthday-select";
import { TimezoneSelect } from "#/core/common/component/timezone-select";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import {
  SHOW_RECOVERY_TOKEN_PATH,
  saveRecoveryToken,
} from "@jupiter/core/auth/recovery-token.server";

import { redirectForLifecycleState } from "~/routes/app/lifecycle/lifecycle-redirects.server";
import { SERVICE_PROPERTIES } from "~/logic/config.server";

const InitCreateWorkspaceFormSchema = z.object({
  userTimezone: z.string(),
  userBirthday: z.string(),
  userBirthYear: z.string().transform((v) => parseInt(v, 10)),
  workspaceName: z.string(),
  workspaceRootAspectName: z.string(),
  workspaceFirstScheduleStreamName: z.string(),
  // A form posts a field once for one value and not at all for none.
  workspaceFeatureFlags: z
    .nativeEnum(WorkspaceFeature)
    .optional()
    .or(z.array(z.nativeEnum(WorkspaceFeature)))
    .transform((v) => (v ? (Array.isArray(v) ? v : [v]) : [])),
});

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getGuestApiClient(request);
  const result = await apiClient.application.loadTopLevelInfo({});
  if (!result.user || !result.user.verified || result.workspace) {
    return redirectForLifecycleState(result);
  }

  return {
    defaultWorkspaceName: result.default_workspace_name,
    defaultRootAspectName: result.default_root_aspect_name,
    defaultFirstScheduleStreamName: result.default_first_schedule_stream_name,
    workspaceFeatureFlagControls: result.workspace_feature_flag_controls,
    defaultWorkspaceFeatureFlags: result.default_workspace_feature_flags,
  };
}

// @secureFn
export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getGuestApiClient(request);
  const form = await parseForm(request, InitCreateWorkspaceFormSchema);

  try {
    const result = await apiClient.application.initCreateWorkspace({
      timezone: form.userTimezone,
      birthday: form.userBirthday,
      birth_year: form.userBirthYear,
      name: form.workspaceName,
      root_aspect_name: form.workspaceRootAspectName,
      first_schedule_stream_name: form.workspaceFirstScheduleStreamName,
      feature_flags: form.workspaceFeatureFlags,
    });

    if (!result.recovery_token) {
      return redirectDocument("/app/workspace");
    }

    return redirect(SHOW_RECOVERY_TOKEN_PATH, {
      headers: {
        "Set-Cookie": await saveRecoveryToken(
          result.recovery_token,
          SERVICE_PROPERTIES.sessionCookieSecure,
        ),
      },
    });
  } catch (error) {
    return handleActionApiError(error);
  }
}

// The two pages of the form: the workspace itself, then the apps it starts with.
type Step = "workspace" | "apps";

export default function InitCreateWorkspace() {
  const loaderData = useLoaderData<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const [step, setStep] = useState<Step>("workspace");
  // Moving on is a submit too, so that Enter in a field does it, but one that
  // stays on the page: nothing is made until the apps are picked.
  const intentHandlers = useMemo(() => ({ next: () => setStep("apps") }), []);

  // What the WebAPI refused is shown by the field it is about, so go back to
  // the page the field is on.
  useEffect(() => {
    if (
      actionData?.theType === "some-error-no-data" &&
      Object.keys(actionData.fieldErrors).some(
        (field) => !field.startsWith("/feature_flags"),
      )
    ) {
      setStep("workspace");
    }
  }, [actionData]);

  return (
    <StandaloneContainer>
      <SmartAppBar>
        <Logo />

        <Title />

        <CommunityLink />

        <DocsHelp size="medium" subject={DocsHelpSubject.ROOT} />
      </SmartAppBar>

      <LifecyclePanel narrow>
        <GlobalError actionResult={actionData} />
        <IntentInterceptorProvider handlers={intentHandlers}>
          <SectionCard
            title={step === "workspace" ? "New Workspace" : "Choose Your Apps"}
            actionsPosition={ActionsPosition.BELOW}
            actions={
              <SectionActions
                // Each page has buttons of its own: were they reused, the
                // press that shows a page could go on to press its button.
                key={step}
                id="init-create-workspace"
                topLevelInfo={EMPTY_CONTEXT}
                inputsEnabled={inputsEnabled}
                actions={
                  step === "workspace"
                    ? [
                        ActionSingle({
                          text: "Next",
                          value: "next",
                          highlight: true,
                        }),
                      ]
                    : [
                        ButtonSingle({
                          text: "Back",
                          onClick: () => setStep("workspace"),
                        }),
                        ActionSingle({
                          text: "Create",
                          value: "create",
                          highlight: true,
                        }),
                      ]
                }
              />
            }
          >
            {/* The names have defaults, not fields, so there is less to fill in
                before getting going. They can be changed later. */}
            <input
              type="hidden"
              name="workspaceName"
              value={loaderData.defaultWorkspaceName}
            />
            <input
              type="hidden"
              name="workspaceRootAspectName"
              value={loaderData.defaultRootAspectName}
            />
            <input
              type="hidden"
              name="workspaceFirstScheduleStreamName"
              value={loaderData.defaultFirstScheduleStreamName}
            />

            {/* Both pages stay in the form, as one post makes the workspace. */}
            <Box hidden={step !== "workspace"}>
              <Stack spacing={1.25} useFlexGap>
                {/* The day and the month are one control. It gets most of the
                    line, so the longest month fits on a phone too. */}
                <Box
                  sx={{
                    display: "grid",
                    gridTemplateColumns: "minmax(0, 5fr) minmax(0, 2fr)",
                    gap: 1.25,
                  }}
                >
                  <BirthdaySelect
                    name="userBirthday"
                    allowNoneBirthday={false}
                    inputsEnabled={inputsEnabled}
                    initialValue={null}
                  />
                  <FormControl fullWidth>
                    <BirthYearSelect
                      label="Your Birth Year"
                      name="userBirthYear"
                      inputsEnabled={inputsEnabled}
                      allowNoneBirthYear={false}
                    />
                  </FormControl>
                </Box>
                <FieldError actionResult={actionData} fieldName="/birthday" />
                <FieldError actionResult={actionData} fieldName="/birth_year" />

                <FormControl fullWidth>
                  <TimezoneSelect
                    id="userTimezone"
                    name="userTimezone"
                    inputsEnabled={inputsEnabled}
                  />
                  <FieldError actionResult={actionData} fieldName="/timezone" />
                </FormControl>
              </Stack>
            </Box>

            <Box hidden={step !== "apps"}>
              <Stack spacing={1.25} useFlexGap>
                <Typography>
                  Pick the apps to start with. You can add or remove apps at any
                  time from the settings. Not sure what they are? Read about{" "}
                  <DocsPageLink page="concepts/apps">
                    what each app does
                  </DocsPageLink>
                  .
                </Typography>
                <WorkspaceAppsPicker
                  name="workspaceFeatureFlags"
                  inputsEnabled={inputsEnabled}
                  featureFlagsControls={loaderData.workspaceFeatureFlagControls}
                  defaultFeatureFlags={loaderData.defaultWorkspaceFeatureFlags}
                />
                <FieldError
                  actionResult={actionData}
                  fieldName="/feature_flags"
                />
              </Stack>
            </Box>
          </SectionCard>
        </IntentInterceptorProvider>
      </LifecyclePanel>
    </StandaloneContainer>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error creating the workspace! Please try again!`,
});

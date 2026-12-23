import {
  FormControl,
  InputLabel,
  OutlinedInput,
  Typography,
} from "@mui/material";
import { styled } from "@mui/material/styles";
import type {
  ActionFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useNavigation } from "react-router";
import { useContext, useState } from "react";
import { z } from "zod";
import { parseForm } from "zodix";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import {
  ActionSingle,
  ButtonSingle,
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import { noErrorSomeData } from "@jupiter/core/infra/action-result";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { TopLevelInfoContext } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

const ParamsSchema = z.object({});

const CreateFormSchema = z.object({
  intent: z.string().optional(),
  name: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: "New MCP key",
};

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, CreateFormSchema);

  try {
    const result = await apiClient.mcpKey.mCpKeyCreate({ name: form.name });
    return noErrorSomeData({ created: true, mcpKey: result.mcp_key });
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function NewMcpKey() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const topLevelInfo = useContext(TopLevelInfoContext);
  const inputsEnabled = navigation.state === "idle";

  const [hasCopied, setHasCopied] = useState(false);

  const successData =
    actionData?.theType === "no-error-some-data" ? actionData.data : null;
  const created = successData?.created === true;
  const mcpKey = successData?.mcpKey ?? null;

  async function copyToClipboard() {
    if (mcpKey) {
      await navigator.clipboard.writeText(mcpKey);
      setHasCopied(true);
    }
  }

  return (
    <EntityPanel
      kind="leaf"
      key="account/mcp-key/new"
      fakeKey="account/mcp-key/new"
      returnLocation="/app/workspace/account"
      inputsEnabled={inputsEnabled}
    >
      <SectionCard
        title="New MCP Key"
        actions={
          <SectionActions
            id="mcp-key-create"
            topLevelInfo={topLevelInfo}
            inputsEnabled={inputsEnabled}
            actions={
              created
                ? [
                    ButtonSingle({
                      text: hasCopied ? "Copied" : "Copy",
                      onClick: copyToClipboard,
                      disabled: hasCopied,
                      highlight: true,
                    }),
                    NavSingle({
                      text: "Close",
                      link: "/app/workspace/account",
                    }),
                  ]
                : [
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
        <GlobalError actionResult={actionData} />

        {!created ? (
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
            />
            <FieldError actionResult={actionData} fieldName="/name" />
          </FormControl>
        ) : mcpKey ? (
          <>
            <Typography variant="body1">
              This is your new MCP key. <em>Store it in a safe place!</em> You
              won&apos;t be able to see it again.
            </Typography>
            <McpKeyBox variant="body2">{mcpKey}</McpKeyBox>
          </>
        ) : null}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/account",
  ParamsSchema,
  {
    error: () => `There was an error creating the MCP key! Please try again!`,
  },
);

const McpKeyBox = styled(Typography)(({ theme }) => ({
  marginTop: "1rem",
  padding: "0.5rem",
  textAlign: "center",
  fontSize: "0.8rem",
  borderRadius: "0.25rem",
  backgroundColor: theme.palette.success.dark,
  color: theme.palette.success.contrastText,
}));

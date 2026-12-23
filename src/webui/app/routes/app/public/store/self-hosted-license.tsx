import { Alert, FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import {
  redirect,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseQuery } from "zodix";
import { StoreFrame } from "@jupiter/core/commerce/components/store-frame";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { FieldError, GlobalError } from "@jupiter/core/infra/component/errors";
import {
  ActionSingle,
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { handleActionApiError } from "@jupiter/core/infra/errors.server";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";
import { SELF_HOSTED_STORE_PATH } from "@jupiter/core/infra/routes";

import { requireStore } from "~/routes/app/public/store/store.server";

const FormSchema = z.object({
  emailAddress: z.string(),
});

const QuerySchema = z.object({
  // Set when the page comes back after asking.
  asked: z.string().optional(),
});

// @secureFn
export async function loader(_: LoaderFunctionArgs) {
  requireStore();
  return null;
}

// @secureFn
export async function action({ request }: ActionFunctionArgs) {
  requireStore();
  const apiClient = await getGuestApiClient(request);
  const form = await parseForm(request, FormSchema);

  try {
    await apiClient.commerce.emailMyLicense({
      email_address: form.emailAddress,
    });

    // The same whoever asked, so that it can't be used to find out who bought.
    return redirect(`${SELF_HOSTED_STORE_PATH}/license?asked=1`);
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function SelfHostedStoreLicense() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const [queryRaw] = useSearchParams();
  const asked = parseQuery(queryRaw, QuerySchema).asked !== undefined;

  return (
    <StoreFrame>
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="Email me my license"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="store-self-hosted-license"
            topLevelInfo={EMPTY_CONTEXT}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Email it to me",
                value: "email",
                highlight: true,
              }),
              NavSingle({
                text: "Back to the store",
                link: SELF_HOSTED_STORE_PATH,
              }),
            ]}
          />
        }
      >
        <Alert severity="info" id="store-license-explain" icon={false}>
          Lost the email with your license? Give the address you paid with, and
          if it has a license subscription, the current file is sent to it.
        </Alert>

        {asked && (
          <Alert severity="success" id="store-license-asked">
            If that address has a license subscription, the file is on its way.
            It can take a few minutes, and a license that was just sent is not
            sent again straight away.
          </Alert>
        )}

        <FormControl fullWidth>
          <InputLabel htmlFor="emailAddress-input" id="emailAddress">
            Email Address
          </InputLabel>
          <OutlinedInput
            id="emailAddress-input"
            label="Email Address"
            name="emailAddress"
            type="email"
            autoComplete="email"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={""}
          />
          <FieldError actionResult={actionData} fieldName="/email_address" />
        </FormControl>
      </SectionCard>
    </StoreFrame>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error sending your license! Please try again!`,
});

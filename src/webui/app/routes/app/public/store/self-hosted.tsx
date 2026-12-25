import { Alert, FormControl, InputLabel, OutlinedInput } from "@mui/material";
import type { ActionFunctionArgs, LoaderFunctionArgs } from "react-router";
import { redirectDocument, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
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

import {
  requireStore,
  selfHostedStoreUrl,
} from "~/routes/app/public/store/store.server";

const FormSchema = z.object({
  licenseeName: z.string(),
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
    const result = await apiClient.commerce.startSelfHostedCheckout({
      licensee_name: form.licenseeName.trim(),
      success_url: selfHostedStoreUrl("/success"),
      cancel_url: selfHostedStoreUrl(),
    });

    // To Stripe's checkout, which is another site, so there is no router to do it.
    return redirectDocument(result.url);
  } catch (error) {
    return handleActionApiError(error);
  }
}

export default function SelfHostedStore() {
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  return (
    <StoreFrame>
      <GlobalError actionResult={actionData} />
      <SectionCard
        title="Buy a license for a self-hosted Thrive"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="store-self-hosted"
            topLevelInfo={EMPTY_CONTEXT}
            inputsEnabled={inputsEnabled}
            actions={[
              ActionSingle({
                text: "Buy a license",
                value: "buy",
                highlight: true,
              }),
              NavSingle({
                text: "I already bought one",
                link: `${SELF_HOSTED_STORE_PATH}/license`,
              }),
            ]}
          />
        }
      >
        <Alert severity="info" id="store-what-you-get" icon={false}>
          A yearly license for one Thrive instance you run yourself, for up to
          five people. It comes as a file, which an administrator of the
          instance uploads under Admin, then License. You get it on the page you
          land on after paying, and by email, and every renewal sends a new one.
          There is no account to make: you pay on Stripe, and Stripe asks for
          the email address the license is sent to.
        </Alert>

        <FormControl fullWidth>
          <InputLabel htmlFor="licenseeName-input" id="licenseeName">
            Licensed to
          </InputLabel>
          <OutlinedInput
            id="licenseeName-input"
            label="Licensed to"
            name="licenseeName"
            autoComplete="organization"
            readOnly={!inputsEnabled}
            disabled={!inputsEnabled}
            defaultValue={""}
          />
          <FieldError actionResult={actionData} fieldName="/licensee_name" />
        </FormControl>
      </SectionCard>
    </StoreFrame>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error starting the purchase! Please try again!`,
});

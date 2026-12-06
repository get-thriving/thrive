import {
  ApiError,
  SelfHostedCheckoutState,
  type LicenseFile,
} from "@jupiter/webapi-client";
import { Alert, Button, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type { LoaderFunctionArgs } from "react-router";
import { useLoaderData, useRevalidator } from "react-router";
import { useEffect, useRef } from "react";
import { StatusCodes } from "http-status-codes";
import { z } from "zod";
import { parseQuery } from "zodix";
import { StoreFrame } from "@jupiter/core/commerce/components/store-frame";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import { makeRootErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import {
  NavSingle,
  SectionActions,
} from "@jupiter/core/infra/component/section-actions";
import {
  ActionsPosition,
  SectionCard,
} from "@jupiter/core/infra/component/section-card";
import { EMPTY_CONTEXT } from "@jupiter/core/infra/top-level-context";
import { getGuestApiClient } from "@jupiter/core/infra/api-clients.server";

import { requireStore } from "~/routes/app/public/store/store.server";
import { SELF_HOSTED_STORE_PATH } from "~/routes/app/public/store/store-paths";

const QuerySchema = z.object({
  // Stripe puts the id of the Checkout session here, when it sends the buyer back.
  session_id: z.string().optional(),
});

// How often the page asks again for a license that isn't in yet, and how many
// times it does before it gives up and says the email will bring it.
const POLL_EVERY_MS = 2000;
const POLL_AT_MOST = 30;

// @secureFn
export async function loader({ request }: LoaderFunctionArgs) {
  requireStore();
  const apiClient = await getGuestApiClient(request);
  const query = parseQuery(request, QuerySchema);

  if (query.session_id === undefined || query.session_id.trim() === "") {
    return { found: false as const };
  }

  try {
    const result = await apiClient.commerce.loadSelfHostedCheckoutResult({
      checkout_session_id: query.session_id.trim(),
    });
    return {
      found: true as const,
      state: result.state,
      licenseFile: result.license_file ?? null,
    };
  } catch (error) {
    // A session that isn't ours, or isn't a session at all.
    if (
      error instanceof ApiError &&
      (error.status === StatusCodes.NOT_FOUND ||
        error.status === StatusCodes.UNPROCESSABLE_ENTITY)
    ) {
      return { found: false as const };
    }
    throw error;
  }
}

function downloadHref(licenseFile: LicenseFile): string {
  return `data:text/plain;charset=utf-8,${encodeURIComponent(licenseFile.text)}`;
}

export default function SelfHostedStoreSuccess() {
  const loaderData = useLoaderData<typeof loader>();
  const revalidator = useRevalidator();
  const asked = useRef(0);

  const waiting =
    loaderData.found && loaderData.state === SelfHostedCheckoutState.WAITING;
  const gaveUp = waiting && asked.current >= POLL_AT_MOST;

  useEffect(() => {
    if (!waiting || asked.current >= POLL_AT_MOST) {
      return;
    }
    const timer = setTimeout(() => {
      asked.current += 1;
      revalidator.revalidate();
    }, POLL_EVERY_MS);
    return () => clearTimeout(timer);
  }, [waiting, loaderData, revalidator]);

  return (
    <StoreFrame>
      <SectionCard
        title="Your Thrive license"
        actionsPosition={ActionsPosition.BELOW}
        actions={
          <SectionActions
            id="store-self-hosted-success"
            topLevelInfo={EMPTY_CONTEXT}
            inputsEnabled={true}
            actions={[
              NavSingle({
                text: "Email it to me again",
                link: `${SELF_HOSTED_STORE_PATH}/license`,
              }),
            ]}
          />
        }
      >
        {!loaderData.found && (
          <Alert severity="error" id="store-not-found">
            This page needs the link Stripe sent you back to after paying. If
            you paid, your license is on its way by email.
          </Alert>
        )}

        {loaderData.found &&
          loaderData.state === SelfHostedCheckoutState.NOT_PAID && (
            <Alert severity="warning" id="store-not-paid">
              The payment was not completed, so there is no license. Nothing was
              charged. <a href={SELF_HOSTED_STORE_PATH}>Go back to the store</a>{" "}
              to try again.
            </Alert>
          )}

        {loaderData.found &&
          loaderData.state === SelfHostedCheckoutState.REFUNDED && (
            <Alert severity="warning" id="store-refunded">
              This payment was refunded, so the license was taken back.
            </Alert>
          )}

        {waiting && !gaveUp && (
          <Alert severity="info" id="store-waiting">
            Thank you! Your payment is being confirmed, and your license will be
            here in a moment.
          </Alert>
        )}

        {gaveUp && (
          <Alert severity="info" id="store-gave-up">
            Your payment went through, but the license is taking longer than
            expected. It will be emailed to you as soon as it is ready.
          </Alert>
        )}

        {loaderData.found &&
          loaderData.state === SelfHostedCheckoutState.READY &&
          loaderData.licenseFile !== null && (
            <Stack spacing={2}>
              <Alert severity="success" id="store-ready">
                Thank you! Here is your license
                {loaderData.licenseFile.licensee_name
                  ? ` for ${loaderData.licenseFile.licensee_name}`
                  : ""}
                , good until{" "}
                {timestampToDate(loaderData.licenseFile.ends_at).toLocaleString(
                  DateTime.DATE_MED,
                )}
                . We also sent it to the email address you gave Stripe.
              </Alert>

              <Button
                variant="contained"
                component="a"
                id="store-download"
                href={downloadHref(loaderData.licenseFile)}
                download={loaderData.licenseFile.file_name}
              >
                Download {loaderData.licenseFile.file_name}
              </Button>

              <Typography>
                To use it, sign in to your Thrive instance as an administrator,
                open Admin, then License, and choose this file. Nothing else
                changes, and your data stays where it is. Each renewal sends a
                new file, which you upload the same way.
              </Typography>
            </Stack>
          )}
      </SectionCard>
    </StoreFrame>
  );
}

export const ErrorBoundary = makeRootErrorBoundary({
  error: () => `There was an error looking up your license! Please try again!`,
});

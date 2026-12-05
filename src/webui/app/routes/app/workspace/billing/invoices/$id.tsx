import { Button, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useLoaderData } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { priceName } from "@jupiter/core/commerce/billing";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { ReadOnlyField } from "@jupiter/core/infra/component/read-only-field";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import { licenseChannelName } from "@jupiter/core/licensing/access";

const ParamsSchema = z.object({
  id: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Invoice"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.application.invoiceLoad({ ref_id: id });
    return { ...result, invoicePageUrl: await invoicePageUrl(apiClient, id) };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

// Stripe's page for the invoice. Its address expires, so it is asked for every
// time and never kept. The rest of the invoice shows even when Stripe can't say.
async function invoicePageUrl(
  apiClient: Awaited<ReturnType<typeof getLoggedInApiClient>>,
  id: string,
): Promise<string | null> {
  try {
    return (await apiClient.application.createInvoicePage({ ref_id: id })).url;
  } catch (error) {
    console.error(`Could not get Stripe's page for invoice ${id}`, error);
    return null;
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

function dateOf(timestamp: string): string {
  return timestampToDate(timestamp).toLocaleString(DateTime.DATE_MED);
}

export default function BillingInvoice() {
  const { invoice, subscription, invoicePageUrl } =
    useLoaderData<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`billing/invoices/${invoice.ref_id}`}
      fakeKey={`billing/invoices/${invoice.ref_id}`}
      returnLocation="/app/workspace/billing"
      inputsEnabled={true}
    >
      <SectionCard title="Invoice">
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField
            id="invoice-status"
            label="Status"
            value={
              invoice.revoked_at
                ? `Refunded on ${dateOf(invoice.revoked_at)}`
                : "Paid"
            }
          />
          <ReadOnlyField
            id="invoice-period"
            label="Paid for"
            value={`${dateOf(invoice.starts_at)} to ${dateOf(invoice.ends_at)}`}
          />
          <ReadOnlyField
            id="invoice-channel"
            label="Sold as"
            value={licenseChannelName(invoice.channel)}
          />
          <ReadOnlyField
            id="invoice-seats"
            label="Seats"
            value={`${invoice.seats}`}
          />
          <ReadOnlyField
            id="invoice-issued"
            label="Recorded"
            value={dateOf(invoice.issued_time)}
          />
          <ReadOnlyField
            id="invoice-stripe-id"
            label="Stripe id"
            value={invoice.stripe_invoice_id}
          />
          {/* A link to another site: a new tab on the web, and the in-app
              browser in the mobile apps. */}
          {invoicePageUrl ? (
            <Button
              id="invoice-view"
              component="a"
              href={invoicePageUrl}
              target="_blank"
              rel="noopener noreferrer"
              variant="outlined"
              sx={{ alignSelf: "flex-start" }}
            >
              View invoice
            </Button>
          ) : (
            <Typography id="invoice-view-unavailable" variant="body2">
              The invoice can&apos;t be fetched from Stripe just now. Try again
              in a moment.
            </Typography>
          )}
        </Stack>
      </SectionCard>

      <SectionCard title="Subscription">
        <EntityStack>
          <EntityCard entityId={`subscription-${subscription.ref_id}`}>
            <EntityLink
              to={`/app/workspace/billing/subscriptions/${subscription.ref_id}`}
            >
              {priceName(subscription.price_lookup_key)}
            </EntityLink>
          </EntityCard>
        </EntityStack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/billing",
  ParamsSchema,
  {
    error: () => `There was an error loading the invoice! Please try again!`,
  },
);

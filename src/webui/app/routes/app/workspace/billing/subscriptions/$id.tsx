import { Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useLoaderData } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import {
  billingIntervalName,
  priceInterval,
  priceName,
  subscriptionStatusName,
} from "@jupiter/core/commerce/billing";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import {
  CardBottomRightChipStack,
  SlimChip,
} from "@jupiter/core/infra/component/chips";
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

const ParamsSchema = z.object({
  id: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Subscription"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    return await apiClient.application.subscriptionLoad({ ref_id: id });
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

function dateOf(timestamp: string): string {
  return timestampToDate(timestamp).toLocaleString(DateTime.DATE_MED);
}

export default function BillingSubscription() {
  const { subscription, invoices } = useLoaderData<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`billing/subscriptions/${subscription.ref_id}`}
      fakeKey={`billing/subscriptions/${subscription.ref_id}`}
      returnLocation="/app/workspace/billing"
      inputsEnabled={true}
    >
      <SectionCard title="Subscription">
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField
            id="subscription-plan"
            label="Plan"
            value={priceName(subscription.price_lookup_key)}
          />
          <ReadOnlyField
            id="subscription-interval"
            label="Billed"
            value={billingIntervalName(
              priceInterval(subscription.price_lookup_key),
            )}
          />
          <ReadOnlyField
            id="subscription-status"
            label="Status"
            value={subscriptionStatusName(subscription.status)}
          />
          <ReadOnlyField
            id="subscription-period-end"
            label={subscription.cancel_at_period_end ? "Ends" : "Renews"}
            value={dateOf(subscription.current_period_end)}
          />
          <ReadOnlyField
            id="subscription-licensee"
            label="Licensee"
            value={subscription.licensee_name ?? "—"}
          />
          <ReadOnlyField
            id="subscription-last-synced"
            label="Last checked with Stripe"
            value={dateOf(subscription.last_synced_at)}
          />
          <ReadOnlyField
            id="subscription-stripe-id"
            label="Stripe id"
            value={subscription.stripe_subscription_id}
          />
        </Stack>
      </SectionCard>

      <SectionCard title="Invoices">
        {invoices.length === 0 ? (
          <Typography id="subscription-invoices-empty" variant="body2">
            Nothing has been paid for yet.
          </Typography>
        ) : (
          <EntityStack>
            {invoices.map((invoice) => (
              <EntityCard
                key={invoice.ref_id}
                entityId={`invoice-${invoice.ref_id}`}
              >
                <EntityLink
                  to={`/app/workspace/billing/invoices/${invoice.ref_id}`}
                >
                  {dateOf(invoice.starts_at)} to {dateOf(invoice.ends_at)}
                </EntityLink>
                <CardBottomRightChipStack>
                  <SlimChip
                    label={invoice.revoked_at ? "Refunded" : "Paid"}
                    size="small"
                  />
                </CardBottomRightChipStack>
              </EntityCard>
            ))}
          </EntityStack>
        )}
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/billing",
  ParamsSchema,
  {
    error: () =>
      `There was an error loading the subscription! Please try again!`,
  },
);

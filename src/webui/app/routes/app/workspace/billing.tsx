import {
  PriceLookupKey,
  type InvoiceSummary,
  type SubscriptionSummary,
} from "@jupiter/webapi-client";
import { Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import {
  redirectDocument,
  useActionData,
  useNavigation,
  useSearchParams,
} from "react-router";
import { z } from "zod";
import { parseForm, parseQuery } from "zodix";
import { BillingPanel } from "@jupiter/core/commerce/components/billing-panel";
import {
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
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { ReadOnlyField } from "@jupiter/core/infra/component/read-only-field";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({ intent: z.literal("subscribe-monthly") }),
  z.object({ intent: z.literal("subscribe-yearly") }),
  z.object({ intent: z.literal("manage-billing") }),
]);

const QuerySchema = z.object({
  // Where Stripe sends the user back to from a checkout.
  checkout: z.enum(["success", "canceled"]).optional(),
});

const BILLING_PATH = "/app/workspace/billing";

// Stripe sends the user back to a page of ours, so it needs the whole address.
function billingUrl(query: string = ""): string {
  return `${SERVICE_PROPERTIES.webUiUrl.replace(/\/+$/, "")}${BILLING_PATH}${query}`;
}

export const handle = {
  displayType: DisplayType.TRUNK,
  label: "Billing",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    return await apiClient.application.loadBilling({});
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "subscribe-monthly":
      case "subscribe-yearly": {
        const result = await apiClient.application.createCheckoutSession({
          price_lookup_key:
            form.intent === "subscribe-monthly"
              ? PriceLookupKey.HOSTED_MONTHLY
              : PriceLookupKey.HOSTED_YEARLY,
          success_url: billingUrl("?checkout=success"),
          cancel_url: billingUrl("?checkout=canceled"),
          portal_return_url: billingUrl(),
        });

        // To Stripe's checkout, or to its portal for someone who already
        // subscribes. It is another site, so there is no router to do it.
        return redirectDocument(result.url);
      }

      case "manage-billing": {
        const result = await apiClient.application.createPortalSession({
          return_url: billingUrl(),
        });

        return redirectDocument(result.url);
      }

      default:
        throw new Response("Bad Intent", { status: 500 });
    }
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

function dateOf(timestamp: string): string {
  return timestampToDate(timestamp).toLocaleString(DateTime.DATE_MED);
}

export default function Billing() {
  const { customer, subscriptions, invoices } =
    useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const [queryRaw] = useSearchParams();
  const query = parseQuery(queryRaw, QuerySchema);

  return (
    <EntityPanel
      kind="trunk"
      key="billing"
      sectionsPanelId="billing"
      title="Billing"
      returnLocation="/app/workspace"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError intent="subscribe-monthly" actionResult={actionData} />
      <GlobalError intent="subscribe-yearly" actionResult={actionData} />
      <GlobalError intent="manage-billing" actionResult={actionData} />

      <StrataSection id="billing-status-section" fixed title="Subscription">
        <BillingPanel
          inputsEnabled={inputsEnabled}
          justSubscribed={query.checkout === "success"}
          checkoutCanceled={query.checkout === "canceled"}
          subscriptions={subscriptions}
        />
      </StrataSection>

      {customer && (
        <StrataSection id="billing-customer-section" title="Billed to">
          <Stack spacing={1.25} useFlexGap>
            <ReadOnlyField
              id="billing-customer-email"
              label="Email"
              value={customer.email ?? "—"}
            />
          </Stack>
        </StrataSection>
      )}

      <StrataSection
        id="billing-subscriptions-section"
        title="Subscriptions"
        items={subscriptions.length}
      >
        {subscriptions.length === 0 ? (
          <Typography id="billing-subscriptions-empty" variant="body2">
            There is no subscription yet.
          </Typography>
        ) : (
          <EntityStack>
            {subscriptions.map((subscription) => (
              <SubscriptionCard
                key={subscription.ref_id}
                subscription={subscription}
              />
            ))}
          </EntityStack>
        )}
      </StrataSection>

      <StrataSection
        id="billing-invoices-section"
        title="Invoices"
        items={invoices.length}
      >
        {invoices.length === 0 ? (
          <Typography id="billing-invoices-empty" variant="body2">
            Nothing has been paid for yet.
          </Typography>
        ) : (
          <EntityStack>
            {invoices.map((invoice) => (
              <InvoiceCard key={invoice.ref_id} invoice={invoice} />
            ))}
          </EntityStack>
        )}
      </StrataSection>

      <NestedOutlet />
    </EntityPanel>
  );
}

function SubscriptionCard(props: { subscription: SubscriptionSummary }) {
  const { subscription } = props;
  return (
    <EntityCard entityId={`subscription-${subscription.ref_id}`}>
      <EntityLink to={`${BILLING_PATH}/subscriptions/${subscription.ref_id}`}>
        {priceName(subscription.price_lookup_key)}
        <Typography
          variant="body2"
          color="text.secondary"
          component="span"
          sx={{ display: "block" }}
        >
          {subscription.cancel_at_period_end ? "Ends" : "Renews"}{" "}
          {dateOf(subscription.current_period_end)}
        </Typography>
      </EntityLink>
      <CardBottomRightChipStack>
        <SlimChip
          label={subscriptionStatusName(subscription.status)}
          size="small"
        />
      </CardBottomRightChipStack>
    </EntityCard>
  );
}

function InvoiceCard(props: { invoice: InvoiceSummary }) {
  const { invoice } = props;
  return (
    <EntityCard entityId={`invoice-${invoice.ref_id}`}>
      <EntityLink to={`${BILLING_PATH}/invoices/${invoice.ref_id}`}>
        {dateOf(invoice.starts_at)} to {dateOf(invoice.ends_at)}
      </EntityLink>
      <CardBottomRightChipStack>
        <SlimChip
          label={invoice.revoked_at ? "Refunded" : "Paid"}
          size="small"
        />
      </CardBottomRightChipStack>
    </EntityCard>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading billing! Please try again!`,
});

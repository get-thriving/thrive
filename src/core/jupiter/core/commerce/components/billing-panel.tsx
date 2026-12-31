import {
  AccessState,
  AppShell,
  type SubscriptionSummary,
} from "@jupiter/webapi-client";
import { Alert, Button, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { useContext } from "react";

import { timestampToDate } from "#/core/common/timestamp";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { useHydrated } from "#/core/infra/component/use-hidrated";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { billingNextStep } from "#/core/commerce/billing";
import { accessStateName } from "#/core/licensing/access";

interface BillingPanelProps {
  inputsEnabled: boolean;
  /** The user came back from a checkout that went through. */
  justSubscribed: boolean;
  /** The user came back from a checkout they left. */
  checkoutCanceled: boolean;
  /** What the user has subscribed to, as far as commerce knows. */
  subscriptions: SubscriptionSummary[];
}

/**
 * Where the user stands with their license, and the one thing to do about it:
 * manage the subscription when there is a license or a subscription in force,
 * update the payment when one failed, and otherwise subscribe, monthly or yearly
 * (see `billingNextStep`).
 *
 * The buttons submit to the closest route's action, as the `subscribe-monthly`,
 * `subscribe-yearly` and `manage-billing` intents. The money is taken on
 * Stripe's pages, never here.
 *
 * The store apps (iOS and Android) sell nothing and send nowhere to buy: the
 * stores' rules forbid buttons, links and wording that point to paying
 * anywhere but the store. They show where the user stands, and say only that
 * this can't be done in the app (ADR 0024). A phone's browser is the web, and
 * has the buttons.
 */
export function BillingPanel(props: BillingPanelProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const frontDoorInfo = useContext(FrontDoorInfoContext);
  const hydrated = useHydrated();

  const access = topLevelInfo.access;
  // The store apps, on phones and tablets. A phone's browser is the web.
  const inMobileApp = frontDoorInfo.appShell === AppShell.MOBILE_CAPACITOR;
  const nextStep = billingNextStep(access, props.subscriptions);
  // The dates depend on the time zone of whoever is looking, so the server
  // draws none of them.
  const endsAt =
    hydrated && access?.ends_at !== undefined && access.ends_at !== null
      ? timestampToDate(access.ends_at).toLocaleString(DateTime.DATE_FULL)
      : null;

  return (
    <Stack spacing={2}>
      {props.justSubscribed && (
        <Alert id="billing-subscribed" severity="success">
          Thank you! Your payment went through, and your license shows up here
          in a moment.
        </Alert>
      )}
      {props.checkoutCanceled && (
        <Alert id="billing-canceled" severity="info">
          Nothing was charged.
        </Alert>
      )}

      <Typography id="billing-state" variant="body1">
        {access === undefined || access === null
          ? "There is no license information to show."
          : accessStateName(access.state)}
        {endsAt !== null && access?.state === AccessState.TRIAL
          ? `. Your trial ends on ${endsAt}.`
          : endsAt !== null
            ? `. It runs until ${endsAt}.`
            : ""}
      </Typography>

      <Typography id="billing-next-step" variant="body2">
        {inMobileApp ? nextStep.storeAppText : nextStep.text}
      </Typography>

      {inMobileApp ? (
        <Typography id="billing-not-in-app" variant="body2">
          Subscriptions can&apos;t be bought or changed in this app.
        </Typography>
      ) : (
        <Stack
          direction="row"
          spacing={1}
          useFlexGap
          sx={{ flexWrap: "wrap", alignItems: "center" }}
        >
          {nextStep.kind === "subscribe" && (
            <>
              <Button
                id="billing-subscribe-monthly"
                variant="contained"
                type="submit"
                name="intent"
                value="subscribe-monthly"
                disabled={!props.inputsEnabled}
              >
                Subscribe monthly
              </Button>
              <Button
                id="billing-subscribe-yearly"
                variant="contained"
                type="submit"
                name="intent"
                value="subscribe-yearly"
                disabled={!props.inputsEnabled}
              >
                Subscribe yearly
              </Button>
            </>
          )}
          {nextStep.kind !== "subscribe" && (
            <Button
              id="billing-manage"
              variant={
                nextStep.kind === "fix-payment" ? "contained" : "outlined"
              }
              type="submit"
              name="intent"
              value="manage-billing"
              disabled={!props.inputsEnabled}
            >
              {nextStep.kind === "fix-payment"
                ? "Update payment method"
                : "Manage billing"}
            </Button>
          )}
        </Stack>
      )}
    </Stack>
  );
}

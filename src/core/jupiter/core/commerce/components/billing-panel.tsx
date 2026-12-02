import { AccessState, AppPlatform } from "@jupiter/webapi-client";
import { Alert, Button, Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import { useContext } from "react";

import { timestampToDate } from "#/core/common/timestamp";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { useHydrated } from "#/core/infra/component/use-hidrated";
import { TopLevelInfoContext } from "#/core/infra/top-level-context";
import { accessStateName } from "#/core/licensing/access";

interface BillingPanelProps {
  inputsEnabled: boolean;
  /** The user came back from a checkout that went through. */
  justSubscribed: boolean;
  /** The user came back from a checkout they left. */
  checkoutCanceled: boolean;
}

/**
 * Where the user stands with their license, and what to do about it: subscribe,
 * monthly or yearly, or manage the subscription they have.
 *
 * The buttons submit to the closest route's action, as the `subscribe-monthly`,
 * `subscribe-yearly` and `manage-billing` intents. The money is taken on
 * Stripe's pages, never here.
 *
 * The mobile apps sell nothing: the stores want their cut of what is sold in
 * an app, so they send the user to the web instead.
 */
export function BillingPanel(props: BillingPanelProps) {
  const topLevelInfo = useContext(TopLevelInfoContext);
  const frontDoorInfo = useContext(FrontDoorInfoContext);
  const hydrated = useHydrated();

  const access = topLevelInfo.access;
  const onMobile =
    frontDoorInfo.appPlatform === AppPlatform.MOBILE_IOS ||
    frontDoorInfo.appPlatform === AppPlatform.MOBILE_ANDROID;
  // Only what has been licensed has something to manage. A trial or a license
  // that ran out may be of a subscription too, but it is also the state of
  // someone who never bought, who the portal turns away.
  const canManage = access?.state !== AccessState.TRIAL;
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

      {onMobile ? (
        <Typography id="billing-on-the-web" variant="body2">
          Subscriptions are managed on the web. Sign in at the web version of
          Thrive to subscribe, or to change or cancel a subscription.
        </Typography>
      ) : (
        <Stack
          direction="row"
          spacing={1}
          useFlexGap
          sx={{ flexWrap: "wrap", alignItems: "center" }}
        >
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
          {canManage && (
            <Button
              id="billing-manage"
              type="submit"
              name="intent"
              value="manage-billing"
              disabled={!props.inputsEnabled}
            >
              Manage billing
            </Button>
          )}
        </Stack>
      )}
    </Stack>
  );
}

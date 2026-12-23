import { AccessState, AppShell, LicenseStatus } from "@jupiter/webapi-client";
import { Link, Stack, Typography } from "@mui/material";
import { useContext } from "react";
import { DateTime } from "luxon";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { redirect, useActionData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm } from "zodix";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import { makeBranchErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import {
  CardBottomRightChipStack,
  SlimChip,
} from "@jupiter/core/infra/component/chips";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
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
import {
  accessStateName,
  licenseSourceName,
  licenseStatusName,
} from "@jupiter/core/licensing/access";
import { LicenseUpload } from "@jupiter/core/licensing/components/license-upload";
import { GlobalPropertiesContext } from "@jupiter/core/config-client";
import { FrontDoorInfoContext } from "@jupiter/core/infra/frontdoor-info-context";
import {
  SELF_HOSTED_STORE_MANAGE_PATH,
  SELF_HOSTED_STORE_PATH,
} from "@jupiter/core/infra/routes";

const UpdateFormSchema = z.discriminatedUnion("intent", [
  z.object({
    intent: z.literal("upload"),
    token: z.string(),
  }),
]);

export const handle = {
  displayType: DisplayType.BRANCH,
  label: "License",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);

  try {
    return await apiClient.admin.adminLoadLicenseInfo({});
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const form = await parseForm(request, UpdateFormSchema);

  try {
    switch (form.intent) {
      case "upload": {
        await apiClient.license.uploadLicense({ token: form.token });

        // The banner, which says where the instance stands, comes from the
        // top level info.
        return redirect("/app/workspace/admin/license?invalidateTopLevel=true");
      }

      default:
        throw new Response("Bad Intent", { status: 400 });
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

export default function AdminLicense() {
  const { access, current, licenses, seats_used } =
    useLoaderDataSafeForAnimation<typeof loader>();
  const actionData = useActionData<typeof action>();
  const navigation = useNavigation();
  const hostedStoreUrl = useContext(GlobalPropertiesContext).hostedGlobalDomain;
  // The store apps (iOS and Android) neither link to the store nor take a
  // license file: their rules forbid pointing to paying anywhere but the
  // store, and unlocking the app with a license key (ADR 0024).
  const inMobileApp =
    useContext(FrontDoorInfoContext).appShell === AppShell.MOBILE_CAPACITOR;
  const inputsEnabled = navigation.state === "idle";

  const seats = access.seats ?? current?.seats ?? null;
  const licensee = access.licensee_name ?? current?.licensee_name ?? null;

  return (
    <EntityPanel
      kind="branch"
      key="admin/license"
      sectionsPanelId="admin-license"
      showPosition={false}
      count={licenses.length}
      returnLocation="/app/workspace/admin"
      inputsEnabled={inputsEnabled}
    >
      <GlobalError actionResult={actionData} />

      <StrataSection id="license-status-section" fixed title="License">
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField
            id="license-state"
            label="State"
            value={accessStateName(access.state)}
          />
          <ReadOnlyField
            id="license-licensee"
            label="Licensee"
            value={licensee ?? "—"}
          />
          <ReadOnlyField
            id="license-seats"
            label="Seats used"
            value={
              seats === null ? `${seats_used}` : `${seats_used} of ${seats}`
            }
          />
          <ReadOnlyField
            id="license-ends"
            label={
              access.state === AccessState.GRACE
                ? "Grace ends"
                : access.state === AccessState.READ_ONLY
                  ? "Ran out"
                  : "Valid until"
            }
            value={access.ends_at ? dateOf(access.ends_at) : "—"}
          />
          {access.state === AccessState.READ_ONLY && (
            <Typography id="license-read-only-note" variant="body2">
              {inMobileApp
                ? "There is no license in force."
                : "There is no license in force. Upload one to carry on."}
            </Typography>
          )}
          {inMobileApp && (
            <Typography id="license-not-in-app" variant="body2">
              Licenses can&apos;t be bought or added in this app.
            </Typography>
          )}
        </Stack>
      </StrataSection>

      {!inMobileApp && (
        <StrataSection id="license-buy-section" title="Buy or manage a license">
          <Typography id="license-buy-note" variant="body2">
            A yearly license for this instance, for up to five people, comes
            from the Thrive store, as a file sent to you by email: upload it
            below. The subscription renews every year, and each renewal sends a
            new file.
          </Typography>
          <Stack direction="row" spacing={2} useFlexGap>
            <Link
              id="license-buy-link"
              href={`${hostedStoreUrl}${SELF_HOSTED_STORE_PATH}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              {access.state === AccessState.LICENSED
                ? "Open the store"
                : "Buy a license"}
            </Link>
            <Link
              id="license-manage-link"
              href={`${hostedStoreUrl}${SELF_HOSTED_STORE_MANAGE_PATH}`}
              target="_blank"
              rel="noopener noreferrer"
            >
              Manage your subscription
            </Link>
          </Stack>
        </StrataSection>
      )}

      {!inMobileApp && (
        <StrataSection id="license-upload-section" title="Upload a license">
          <LicenseUpload inputsEnabled={inputsEnabled} />
        </StrataSection>
      )}

      <StrataSection
        id="license-history-section"
        title="History"
        items={licenses.length}
      >
        {licenses.length === 0 ? (
          <Typography id="license-history-empty" variant="body2">
            No license has been installed here yet.
          </Typography>
        ) : (
          <EntityStack>
            {licenses.map((installed) => (
              <EntityCard
                key={installed.ref_id}
                entityId={`license-${installed.ref_id}`}
              >
                <EntityLink
                  to={`/app/workspace/admin/license/${installed.ref_id}`}
                >
                  {installed.licensee_name ??
                    licenseSourceName(installed.source)}
                  {" — "}
                  {installed.seats} {installed.seats === 1 ? "seat" : "seats"}
                  <Typography
                    variant="body2"
                    color="text.secondary"
                    component="span"
                    sx={{ display: "block" }}
                  >
                    {licenseSourceName(installed.source)},{" "}
                    {dateOf(installed.starts_at)} to {dateOf(installed.ends_at)}
                  </Typography>
                </EntityLink>
                <CardBottomRightChipStack>
                  <SlimChip
                    label={
                      installed.status === LicenseStatus.ACTIVE &&
                      installed.state
                        ? accessStateName(installed.state)
                        : licenseStatusName(installed.status)
                    }
                    size="small"
                    color={
                      installed.ref_id === current?.ref_id
                        ? "primary"
                        : "default"
                    }
                  />
                </CardBottomRightChipStack>
              </EntityCard>
            ))}
          </EntityStack>
        )}
      </StrataSection>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeBranchErrorBoundary(
  "/app/workspace/admin",
  z.object({}),
  {
    error: () => `There was an error loading the license! Please try again!`,
  },
);

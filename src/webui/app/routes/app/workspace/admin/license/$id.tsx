import { Stack } from "@mui/material";
import { DateTime } from "luxon";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useLoaderData } from "react-router";
import { z } from "zod";
import { parseParams } from "zodix";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { ReadOnlyField } from "@jupiter/core/infra/component/read-only-field";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { handleLoaderApiError } from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import {
  accessStateName,
  licenseChannelName,
  licenseSourceName,
  licenseStatusName,
} from "@jupiter/core/licensing/access";

const ParamsSchema = z.object({
  id: z.string(),
});

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("License"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const result = await apiClient.admin.adminLoadLicense({ ref_id: id });
    return { license: result.license };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

function dateOf(timestamp: string): string {
  return timestampToDate(timestamp).toLocaleString(DateTime.DATE_MED);
}

export default function AdminLicenseDetails() {
  const { license } = useLoaderData<typeof loader>();

  return (
    <EntityPanel
      kind="leaf"
      key={`admin/license/${license.ref_id}`}
      fakeKey={`admin/license/${license.ref_id}`}
      returnLocation="/app/workspace/admin/license"
      inputsEnabled={true}
    >
      <SectionCard title="License">
        <Stack spacing={1.25} useFlexGap>
          <ReadOnlyField
            id="license-licensee"
            label="Licensee"
            value={license.licensee_name ?? "—"}
          />
          <ReadOnlyField
            id="license-licensee-email"
            label="Licensee email"
            value={license.licensee_email ?? "—"}
          />
          <ReadOnlyField
            id="license-status"
            label="State"
            value={
              license.state
                ? accessStateName(license.state)
                : licenseStatusName(license.status)
            }
          />
          <ReadOnlyField
            id="license-source"
            label="Source"
            value={licenseSourceName(license.source)}
          />
          <ReadOnlyField
            id="license-channel"
            label="Sold as"
            value={licenseChannelName(license.channel)}
          />
          <ReadOnlyField
            id="license-seats"
            label="Seats"
            value={`${license.seats}`}
          />
          <ReadOnlyField
            id="license-starts"
            label="Starts"
            value={dateOf(license.starts_at)}
          />
          <ReadOnlyField
            id="license-ends"
            label="Ends"
            value={dateOf(license.ends_at)}
          />
          <ReadOnlyField
            id="license-grace"
            label="Grace"
            value={`${license.grace_days} ${
              Number(license.grace_days) === 1 ? "day" : "days"
            }, until ${dateOf(license.grace_ends_at)}`}
          />
          <ReadOnlyField
            id="license-installed"
            label="Installed"
            value={dateOf(license.installed_time)}
          />
          <ReadOnlyField
            id="license-jti"
            label="License id"
            value={license.jti}
          />
        </Stack>
      </SectionCard>
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/admin/license",
  ParamsSchema,
  {
    error: () => `There was an error loading the license! Please try again!`,
  },
);

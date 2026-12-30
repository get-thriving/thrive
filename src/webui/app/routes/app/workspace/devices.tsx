import { Typography } from "@mui/material";
import type {
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import {
  EntityCard,
  EntityLink,
} from "@jupiter/core/infra/component/entity-card";
import { EntityStack } from "@jupiter/core/infra/component/entity-stack";
import { makeTrunkErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { NestedOutlet } from "@jupiter/core/infra/component/layout/nested-outlet";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { useLoaderDataSafeForAnimation } from "@jupiter/core/infra/component/use-loader-data-for-animation";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { DeviceView } from "@jupiter/core/users/sub/device/components/device-view";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";

export const handle = {
  displayType: DisplayType.TRUNK,
  label: "Devices",
};

export async function loader({ request }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const [result, currentId] = await Promise.all([
    apiClient.users.deviceFind({}),
    currentDeviceId(request),
  ]);

  return {
    devices: result.devices,
    currentRefId: result.devices.find((d) => d.device_id === currentId)?.ref_id,
  };
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function Devices() {
  const loaderData = useLoaderDataSafeForAnimation<typeof loader>();

  return (
    <EntityPanel
      kind="trunk"
      sectionsPanelId="devices"
      title="Devices"
      key="devices"
      returnLocation="/app/workspace"
    >
      <StrataSection
        id="your-devices-section"
        fixed
        title="Your devices"
        summary={`${loaderData.devices.length}`}
        items={loaderData.devices.length}
      >
        <Typography variant="body1">
          The browsers and apps you use Thrive on. One you have not used for 90
          days leaves this list by itself.
        </Typography>
        {loaderData.devices.length === 0 && (
          <Typography variant="body2" sx={{ mt: 1 }}>
            There are none yet. This one shows up the next time you open Thrive
            on it.
          </Typography>
        )}
        <EntityStack>
          {loaderData.devices.map((device) => (
            <EntityCard
              entityId={`device-${device.ref_id}`}
              key={`device-${device.ref_id}`}
            >
              <EntityLink to={`/app/workspace/devices/${device.ref_id}`}>
                <DeviceView
                  device={device}
                  isCurrent={device.ref_id === loaderData.currentRefId}
                />
              </EntityLink>
            </EntityCard>
          ))}
        </EntityStack>
      </StrataSection>

      <NestedOutlet />
    </EntityPanel>
  );
}

export const ErrorBoundary = makeTrunkErrorBoundary("/app/workspace", {
  error: () => `There was an error loading your devices! Please try again!`,
});

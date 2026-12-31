import type { Device } from "@jupiter/webapi-client";
import { Typography } from "@mui/material";

import { EntityCard, EntityLink } from "#/core/infra/component/entity-card";
import { EntityStack } from "#/core/infra/component/entity-stack";
import { DeviceView } from "#/core/users/sub/device/components/device-view";

interface DeviceListProps {
  devices: Device[];
  /** The id of the one the page is open on, if it is among them. */
  currentDeviceId?: string;
  /** Those that get notifications, if any do. */
  notifiedDeviceRefIds?: string[];
}

/** The devices of a user, each leading to where it can be renamed (ADR 0031). */
export function DeviceList(props: DeviceListProps) {
  return (
    <>
      <Typography variant="body2">
        The browsers and apps you use Thrive on. One you have not used for 90
        days leaves this list by itself.
      </Typography>
      {props.devices.length === 0 && (
        <Typography variant="body2">
          There are none yet. This one shows up the next time you open Thrive on
          it.
        </Typography>
      )}
      <EntityStack>
        {props.devices.map((device) => (
          <EntityCard
            entityId={`device-${device.ref_id}`}
            key={`device-${device.ref_id}`}
          >
            <EntityLink to={`/app/workspace/account/devices/${device.ref_id}`}>
              <DeviceView
                device={device}
                isCurrent={device.device_id === props.currentDeviceId}
                isNotified={
                  props.notifiedDeviceRefIds?.includes(device.ref_id) ?? false
                }
              />
            </EntityLink>
          </EntityCard>
        ))}
      </EntityStack>
    </>
  );
}

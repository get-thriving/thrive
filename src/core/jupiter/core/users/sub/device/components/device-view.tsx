import type { Device } from "@jupiter/webapi-client";
import { Box, Typography } from "@mui/material";
import { DateTime } from "luxon";

import { aDateToDate } from "#/core/common/adate";
import { SlimChip } from "#/core/infra/component/chips";
import { deviceKind } from "#/core/users/sub/device/device-name";

interface DeviceViewProps {
  device: Device;
  /** Whether it is the one the page is open on. */
  isCurrent: boolean;
  /** Whether it gets notifications. */
  isNotified: boolean;
}

/** Displays a device as its name, what it is and when it was last seen. */
export function DeviceView(props: DeviceViewProps) {
  const { device, isCurrent, isNotified } = props;
  return (
    <Box sx={{ minWidth: 0 }}>
      <Box sx={{ display: "flex", alignItems: "center", gap: 1 }}>
        <Typography variant="body1" sx={{ overflowWrap: "anywhere" }}>
          {device.name}
        </Typography>
        {isCurrent && <SlimChip label="This device" color="primary" />}
        {isNotified && <SlimChip label="Notifications on" color="default" />}
      </Box>
      <Typography variant="body2" color="text.secondary">
        {deviceKind(device)}. Last used{" "}
        {aDateToDate(device.last_seen_on).toLocaleString(DateTime.DATE_MED)}.
      </Typography>
    </Box>
  );
}

import { NotificationKind } from "@jupiter/webapi-client";
import { Stack, Typography } from "@mui/material";
import { DateTime } from "luxon";
import type {
  ActionFunctionArgs,
  LoaderFunctionArgs,
  ShouldRevalidateFunction,
} from "react-router";
import { useActionData, useLoaderData, useNavigation } from "react-router";
import { z } from "zod";
import { parseForm, parseParams } from "zodix";
import { aDateToDate } from "@jupiter/core/common/adate";
import { timestampToDate } from "@jupiter/core/common/timestamp";
import {
  noErrorNoData,
  noErrorSomeData,
} from "@jupiter/core/infra/action-result";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { makeLeafErrorBoundary } from "@jupiter/core/infra/component/error-boundary";
import { GlobalError } from "@jupiter/core/infra/component/errors";
import {
  InlineTextRow,
  needsText,
} from "@jupiter/core/infra/component/inline-text-row";
import { EntityPanel } from "@jupiter/core/infra/component/layout/entity-panel";
import { SectionCard } from "@jupiter/core/infra/component/section-card";
import { DisplayType } from "@jupiter/core/infra/component/use-nested-entities";
import {
  handleActionApiError,
  handleLoaderApiError,
} from "@jupiter/core/infra/errors.server";
import { standardShouldRevalidate } from "@jupiter/core/infra/should-revalidate";
import { StrataSection } from "@jupiter/core/infra/component/strata-section";
import { strataEntityLabel } from "@jupiter/core/infra/strata/strata-entity-label";
import { DeviceNotifications } from "@jupiter/core/notifications/components/device-notifications";
import { loadNotifications } from "@jupiter/core/notifications/load-notifications.server";
import { deviceKind } from "@jupiter/core/users/sub/device/device-name";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";

const ParamsSchema = z.object({
  id: z.string(),
});

// Its rows (ADR 0029).
const RowFormSchema = z.discriminatedUnion("row", [
  z.object({
    intent: z.literal("row"),
    row: z.literal("name"),
    name: z.string(),
  }),
  z.object({
    intent: z.literal("row"),
    row: z.literal("notifications"),
    // All that the device gets, which can be none.
    kinds: z
      .string()
      .transform((kinds) => kinds.split(",").filter((kind) => kind !== ""))
      .pipe(z.array(z.nativeEnum(NotificationKind))),
  }),
]);

export const handle = {
  displayType: DisplayType.LEAF,
  label: strataEntityLabel("Device"),
};

export async function loader({ request, params }: LoaderFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);

  try {
    const [result, notifications, deviceId] = await Promise.all([
      apiClient.users.deviceLoad({ ref_id: id }),
      loadNotifications(apiClient),
      currentDeviceId(request),
    ]);

    return {
      device: result.device,
      isCurrent: result.device.device_id === deviceId,
      // Null on an instance that sends none.
      notifications: notifications && {
        publicKey: notifications.web_push_public_key,
        ofDevice: notifications.devices.find((it) => it.device_ref_id === id),
      },
    };
  } catch (error) {
    handleLoaderApiError(error);
  }
}

export async function action({ request, params }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { id } = parseParams(params, ParamsSchema);
  const intent = (await request.clone().formData()).get("intent");

  try {
    if (intent === "send-test") {
      const { answer } = await apiClient.application.notificationsSendTest({
        device_ref_id: id,
      });
      return noErrorSomeData({ answer });
    }

    // A row stays on the page, which loads again, as its title shows the name.
    const row = await parseForm(request, RowFormSchema);
    switch (row.row) {
      case "name":
        await apiClient.users.deviceRename({ ref_id: id, name: row.name });
        break;
      case "notifications":
        await apiClient.application.notificationsChoose({
          device_ref_id: id,
          kinds: row.kinds,
        });
        break;
    }
    return noErrorNoData();
  } catch (error) {
    return handleActionApiError(error);
  }
}

export const shouldRevalidate: ShouldRevalidateFunction =
  standardShouldRevalidate;

export default function DeviceEdit() {
  const actionData = useActionData<typeof action>();
  const loaderData = useLoaderData<typeof loader>();
  const navigation = useNavigation();
  const inputsEnabled = navigation.state === "idle";

  const { device, notifications } = loaderData;
  const deviceAction = `/app/workspace/account/devices/${device.ref_id}`;

  return (
    <EntityPanel
      kind="leaf"
      key={`account/devices/${device.ref_id}`}
      fakeKey={`account/devices/${device.ref_id}`}
      returnLocation="/app/workspace/account"
      inputsEnabled={inputsEnabled}
    >
      <SectionCard title={`Device: ${device.name}`}>
        <GlobalError actionResult={actionData} />

        <InlineTextRow
          action={deviceAction}
          row="name"
          field="name"
          label="Name"
          saved={device.name}
          inputsEnabled={inputsEnabled}
          validate={needsText("A device needs a name")}
        />

        <Stack spacing={1}>
          <Typography variant="body2">{deviceKind(device)}</Typography>
          <Typography variant="body2">
            First used{" "}
            {timestampToDate(device.created_time).toLocaleString(
              DateTime.DATE_MED,
            )}
          </Typography>
          <Typography variant="body2">
            Last used{" "}
            {aDateToDate(device.last_seen_on).toLocaleString(DateTime.DATE_MED)}
          </Typography>
        </Stack>
      </SectionCard>

      {notifications && (
        <StrataSection id="notifications-section" title="Notifications">
          <DeviceNotifications
            device={device}
            action={deviceAction}
            notifications={notifications.ofDevice}
            isCurrent={loaderData.isCurrent}
            publicKey={notifications.publicKey}
            inputsEnabled={inputsEnabled}
          />
        </StrataSection>
      )}
    </EntityPanel>
  );
}

export const ErrorBoundary = makeLeafErrorBoundary(
  "/app/workspace/account",
  ParamsSchema,
  {
    notFound: (params) => `Could not find device ${params.id}!`,
    error: () => `There was an error loading the device! Please try again!`,
  },
);

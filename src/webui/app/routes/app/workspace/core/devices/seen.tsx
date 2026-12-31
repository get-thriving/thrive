import type { ActionFunctionArgs } from "react-router";
import { data } from "react-router";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { getLoggedInApiClient } from "@jupiter/core/infra/api-clients.server";
import { registerDevice } from "@jupiter/core/users/sub/device/register-device.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

/** Notes that the device is used today, for a page that stays open (`DeviceSeenKeeper`). */
export async function action({ request }: ActionFunctionArgs) {
  const apiClient = await getLoggedInApiClient(request);
  const { user } = await apiClient.users.userLoad({});
  const deviceCookie = await registerDevice(
    request,
    apiClient,
    user,
    SERVICE_PROPERTIES.sessionCookieSecure,
  );

  return data(
    noErrorNoData(),
    deviceCookie ? { headers: { "Set-Cookie": deviceCookie } } : undefined,
  );
}

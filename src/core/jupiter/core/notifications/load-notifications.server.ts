import {
  type ApiClient,
  JupiterNotificationsBackend,
  type NotificationsLoadResult,
} from "@jupiter/webapi-client";

import { GLOBAL_PROPERTIES } from "#/core/config-server";

/**
 * When the user gets their nudges and on which devices, or null on an instance
 * that sends none, which shows no settings for them either (ADR 0032).
 */
export async function loadNotifications(
  apiClient: ApiClient,
): Promise<NotificationsLoadResult | null> {
  if (
    GLOBAL_PROPERTIES.notificationsBackend !== JupiterNotificationsBackend.PUSH
  ) {
    return null;
  }
  return await apiClient.application.notificationsLoad({});
}

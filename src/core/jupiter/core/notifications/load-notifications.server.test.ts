// @vitest-environment node
import {
  type ApiClient,
  JupiterNotificationsBackend,
  PushChannel,
} from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import { loadNotifications } from "#/core/notifications/load-notifications.server";
import { aNotificationSettings } from "#/core/notifications/testing/notifications";
import { apiClient } from "#/core/testing/fake-api-client";

const { globalProperties } = vi.hoisted(() => ({
  globalProperties: { notificationsBackend: "" },
}));
vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: globalProperties,
}));

const load = () => loadNotifications(apiClient as unknown as ApiClient);

describe("loadNotifications", () => {
  it("gives what the WebAPI has, where they are sent", async () => {
    globalProperties.notificationsBackend = JupiterNotificationsBackend.PUSH;
    const loaded = {
      notification_settings: aNotificationSettings(),
      devices: [],
      channels: [PushChannel.WEB_PUSH],
      web_push_public_key: "key",
    };
    apiClient.application.notificationsLoad.mockResolvedValue(loaded);

    expect(await load()).toEqual(loaded);
  });

  it("asks for nothing where none are sent", async () => {
    globalProperties.notificationsBackend = JupiterNotificationsBackend.NOOP;

    expect(await load()).toBeNull();
    expect(apiClient.application.notificationsLoad).not.toHaveBeenCalled();
  });
});

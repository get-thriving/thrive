import { PushChannel } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { pushOffering } from "#/core/notifications/push-offering";

describe("pushOffering", () => {
  it("has the channels, and the key of browsers", () => {
    expect(
      pushOffering({
        channels: [PushChannel.WEB_PUSH],
        web_push_public_key: "key",
      }),
    ).toEqual({ channels: [PushChannel.WEB_PUSH], publicKey: "key" });
  });

  it("goes without the key", () => {
    expect(pushOffering({ channels: [] })).toEqual({
      channels: [],
      publicKey: null,
    });
  });
});

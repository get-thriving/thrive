// @vitest-environment node
import { Env } from "@jupiter/webapi-client";
import { afterEach, describe, expect, it, vi } from "vitest";

import { isAllowedOauthCallbackUrl } from "#/core/auth/oauth-callback-url.server";
import { GLOBAL_PROPERTIES } from "#/core/config-server";

vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    env: "production",
    hostedGlobalWebUiUrl: "https://app.example.com",
    globalHostedInfraRoot: "onrender.com",
  },
}));

const LOCAL_WEBUI = "http://localhost:10020";

function allowed(url: string): boolean {
  return isAllowedOauthCallbackUrl(url, LOCAL_WEBUI);
}

describe("isAllowedOauthCallbackUrl", () => {
  afterEach(() => {
    GLOBAL_PROPERTIES.env = Env.PRODUCTION;
    GLOBAL_PROPERTIES.globalHostedInfraRoot = "onrender.com";
  });

  it("allows the hosted WebUI and instances on the infra root", () => {
    expect(allowed("https://app.example.com/app/init")).toBe(true);
    expect(allowed("https://APP.example.com/app/init")).toBe(true);
    expect(allowed("https://jupiter-webui-x.onrender.com/app/init")).toBe(true);
    expect(allowed("https://onrender.com/app/init")).toBe(true);
  });

  it("refuses any other host", () => {
    expect(allowed("https://evil.example.org/steal")).toBe(false);
    expect(allowed("https://app.example.com.evil.org/steal")).toBe(false);
    expect(allowed("https://notonrender.com/steal")).toBe(false);
    expect(allowed("not a url")).toBe(false);
  });

  it("refuses anything but a web page", () => {
    expect(allowed("javascript:alert(1)")).toBe(false);
    expect(allowed("data:text/html,hi")).toBe(false);
    expect(allowed("http://app.example.com/app/init")).toBe(false);
  });

  it("matches nothing on an empty infra root", () => {
    GLOBAL_PROPERTIES.globalHostedInfraRoot = "";

    expect(allowed("https://evil.example.org./steal")).toBe(false);
    expect(allowed("https://app.example.com/app/init")).toBe(true);
  });

  it("allows this WebUI, over http too, only locally", () => {
    expect(allowed(`${LOCAL_WEBUI}/app/init`)).toBe(false);

    GLOBAL_PROPERTIES.env = Env.LOCAL;

    expect(allowed(`${LOCAL_WEBUI}/app/init`)).toBe(true);
    expect(allowed("http://evil.example.org/steal")).toBe(false);
  });
});

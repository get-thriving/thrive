// @vitest-environment node
import { mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { config } from "dotenv";
import {
  Env,
  Hosting,
  JupiterAuthProvider,
  JupiterCommerceBackend,
  JupiterNotificationsBackend,
} from "@jupiter/webapi-client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// The instance a Render service is configured with, to be named after its branch.
const TO_FILL_INSTANCE = "TO-FILL";

vi.mock("dotenv", () => ({ config: vi.fn() }));

async function load(env: Record<string, string | undefined>) {
  for (const [key, value] of Object.entries(env)) {
    vi.stubEnv(key, value);
  }
  vi.resetModules();
  return await import("#/core/config-server");
}

const BASE = {
  UNIVERSE: "dev",
  ENV: "local",
  INSTANCE: "ada-dev",
  VERSION: "1.2.3",
  RENDER: undefined,
  HOSTING: undefined,
  AUTH_PROVIDER: undefined,
  COMMERCE: undefined,
  NOTIFICATIONS: undefined,
  TELEMETRY: undefined,
  SENTRY_DSN: undefined,
  WEBUI_URL: "http://localhost:10020",
  PUBLISHED_URL: "http://localhost:10030",
  HOSTED_GLOBAL_WEBUI_URL: "https://app.example.org",
  HOSTED_GLOBAL_PUBLISHED_URL: "https://pub.example.org",
};

describe("the server's global properties", () => {
  beforeEach(() => {
    vi.mocked(config).mockClear();
  });

  afterEach(() => {
    vi.unstubAllEnvs();
  });

  it("reads Config.global quietly, with the defaults filled in", async () => {
    const { GLOBAL_PROPERTIES } = await load(BASE);

    expect(config).toHaveBeenCalledWith({
      path: `${process.cwd()}/../Config.global`,
      quiet: true,
    });
    expect(GLOBAL_PROPERTIES).toMatchObject({
      universe: "dev",
      hosting: Hosting.LOCAL,
      env: "local",
      instance: "ada-dev",
      version: "1.2.3",
      authProvider: JupiterAuthProvider.LOCAL,
      telemetry: "local",
      sentryDsn: "",
      crmBackend: "noop",
      commerceBackend: JupiterCommerceBackend.NOOP,
      notificationsBackend: JupiterNotificationsBackend.NOOP,
      locationResolver: "noop",
    });
  });

  it("never signs in with Google or Apple on a self-hosted instance", async () => {
    const { GLOBAL_PROPERTIES } = await load({
      ...BASE,
      HOSTING: "self-hosted",
      AUTH_PROVIDER: "google-apple",
    });

    expect(GLOBAL_PROPERTIES.hosting).toBe(Hosting.SELF_HOSTED);
    expect(GLOBAL_PROPERTIES.authProvider).toBe(JupiterAuthProvider.LOCAL);
  });

  it("names a Render instance after its branch", async () => {
    const { GLOBAL_PROPERTIES } = await load({
      ...BASE,
      RENDER: "true",
      INSTANCE: TO_FILL_INSTANCE,
      RENDER_GIT_BRANCH: "claude/a/b",
    });

    expect(GLOBAL_PROPERTIES.instance).toBe("claude--a--b");
  });

  it("trims the DSN and refuses a backend it does not know", async () => {
    expect(
      (await load({ ...BASE, SENTRY_DSN: "  https://k@s/1 \n" }))
        .GLOBAL_PROPERTIES.sentryDsn,
    ).toBe("https://k@s/1");
    await expect(load({ ...BASE, COMMERCE: "paypal" })).rejects.toThrow(
      "Invalid COMMERCE",
    );
    await expect(load({ ...BASE, NOTIFICATIONS: "pigeon" })).rejects.toThrow(
      "Invalid NOTIFICATIONS",
    );
  });

  it("links to the hosted services only from Thrive's production", async () => {
    const { resolvePublishedUrl, resolveWebUiUrl, GLOBAL_PROPERTIES } =
      await load(BASE);

    expect(resolveWebUiUrl(GLOBAL_PROPERTIES)).toBe("http://localhost:10020");
    expect(resolvePublishedUrl(GLOBAL_PROPERTIES)).toBe(
      "http://localhost:10030",
    );

    const production = {
      ...GLOBAL_PROPERTIES,
      universe: "thrive",
      env: Env.PRODUCTION,
    } as typeof GLOBAL_PROPERTIES;
    expect(resolveWebUiUrl(production)).toBe("https://app.example.org");
    expect(resolvePublishedUrl(production)).toBe("https://pub.example.org");
  });

  it("loads a project's config, and its secrets over it when there are some", async () => {
    const { loadConfigProjectEnv } = await load(BASE);
    vi.mocked(config).mockClear();

    loadConfigProjectEnv("/nowhere/Config.project");
    expect(config).toHaveBeenCalledTimes(1);

    const dir = mkdtempSync(join(tmpdir(), "config-project-"));
    writeFileSync(join(dir, "Config.project.secret"), "SECRET=1");
    vi.mocked(config).mockClear();
    loadConfigProjectEnv(join(dir, "Config.project"));
    expect(config).toHaveBeenLastCalledWith({
      path: join(dir, "Config.project.secret"),
      override: true,
      quiet: true,
    });
  });

  it("prints a banner with what the service runs with", async () => {
    const { logServiceStartupBanner } = await load(BASE);
    const log = vi.spyOn(console, "log").mockImplementation(() => {});

    logServiceStartupBanner("WebUI");

    const printed = log.mock.calls.map((call) => call[0]).join("\n");
    expect(printed).toContain("Starting Jupiter WebUI:");
    expect(printed).toContain("Instance: ada-dev");
    log.mockRestore();
  });
});

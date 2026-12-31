import { resolve } from "node:path";

import { telemetryBuildConfig } from "@jupiter/shell/telemetry";
import { shellViteConfig } from "@jupiter/shell/vite";
import { config } from "dotenv";

config({
  path: ["Config.project", "../Config.global", "../../secrets/Config.secrets"],
});

export default shellViteConfig({
  platform: "desktop",
  outDir: resolve(import.meta.dirname, "dist"),
  adapter: resolve(import.meta.dirname, "src/adapter.js"),
  // The pages are loaded from file://, so every URL has to be relative.
  base: "./",
  title: process.env.PUBLIC_NAME as string,
  clientVersion: process.env.VERSION as string,
  isLocal: process.env.ENV === "local",
  // The DSN is the desktop project's, from `terraform output sentry_dsns`.
  telemetry: telemetryBuildConfig({
    dsn: process.env.SENTRY_DSN_DESKTOP,
    environment: process.env.ENV as string,
    isProduction: process.env.ENV === "production",
    variable: "SENTRY_DSN_DESKTOP",
  }),
});

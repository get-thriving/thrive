import { existsSync } from "node:fs";
import { resolve } from "node:path";

import { telemetryBuildConfig } from "@jupiter/shell/telemetry";
import { shellViteConfig } from "@jupiter/shell/vite";
import { config } from "dotenv";

import { Env } from "../../gen/ts/webapi-client/dist/index.js";

config({
  path: ["Config.project", "../Config.global", "../../secrets/Config.secrets"],
});

let hostedGlobalWebUiUrl = process.env.HOSTED_GLOBAL_WEBUI_URL as string;
if (process.env.ENV === Env.LOCAL && process.env.BUILD_TARGET === "android") {
  hostedGlobalWebUiUrl = hostedGlobalWebUiUrl.replace("localhost", "10.0.2.2");
}

export default shellViteConfig({
  platform: "mobile",
  outDir: resolve(import.meta.dirname, "dist"),
  adapter: resolve(import.meta.dirname, "src/adapter.js"),
  base: "/",
  title: process.env.PUBLIC_NAME as string,
  clientVersion: process.env.VERSION as string,
  isLocal: process.env.ENV === Env.LOCAL,
  // The DSN is the mobile project's, from `terraform output sentry_dsns`.
  telemetry: telemetryBuildConfig({
    dsn: process.env.SENTRY_DSN_MOBILE,
    environment: process.env.ENV as string,
    isProduction: process.env.ENV === Env.PRODUCTION,
    variable: "SENTRY_DSN_MOBILE",
  }),
  config: {
    hostedGlobalWebUiUrl,
    frontDoorPattern: process.env.FRONTDOOR_PATTERN,
    // What Android gets pushes with. An app without it crashes when it asks to.
    hasFirebase: existsSync(
      resolve(import.meta.dirname, "android/app/google-services.json"),
    ),
  },
});

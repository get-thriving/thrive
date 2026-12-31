// The mobile (Capacitor) adapter for the shared shell pages in @jupiter/shell.

import { Capacitor, CapacitorHttp, registerPlugin } from "@capacitor/core";
import { Device } from "@capacitor/device";
import { Preferences } from "@capacitor/preferences";
import { SplashScreen } from "@capacitor/splash-screen";
import { checkServer as checkServerWith } from "@jupiter/shell/check-server";
import { deviceIdForServer } from "@jupiter/shell/device-id";
import {
  buildSentryOptions,
  captureReport,
  reportingEnabled,
} from "@jupiter/shell/telemetry";

import { AppDistribution } from "../../../gen/ts/webapi-client/gen/models/AppDistribution";
import { AppPlatform } from "../../../gen/ts/webapi-client/gen/models/AppPlatform";

const CONFIG = __SHELL_CONFIG__;
// No entry means the official server, so a build always follows its own.
const SERVER_URL_KEY = "serverUrl";
// A `ShellFeature` of the WebUI's (`frontdoor.ts` in core).
const PUSH_NOTIFICATIONS = "push-notifications";

export const canExit = false;

export async function exit() {}

export async function init() {
  // Before the splash screen goes, so that what goes wrong in the pages that
  // follow is reported. A failure to start reporting must not stop the app.
  await startTelemetry().catch((err) => {
    console.error(`Could not start reporting errors: ${err.message}`);
  });
  await SplashScreen.hide();
}

// The SDK, once started, for `report`.
let sentry = null;

// Starts reporting if this build has a DSN and the app points at the official
// server (ADR 0026). Every shell page runs this as it loads, so a person who
// picks a self-hosted server stops reporting at once.
//
// The native SDK, which catches the crashes the WebView can't, lives as long as
// the app's process, longer than a page. So when a page finds that the app
// should not report, it shuts down one an earlier page started.
async function startTelemetry() {
  const { serverUrl, hostedGlobalUrl } = await getServerInfo();
  const { dsn, environment } = CONFIG.telemetry;
  if (!reportingEnabled({ dsn, serverUrl, hostedGlobalUrl })) {
    await registerPlugin("SentryCapacitor")
      .closeNativeSdk()
      .catch(() => {});
    return;
  }

  const Sentry = await import("@sentry/capacitor");
  Sentry.init({
    ...buildSentryOptions({
      dsn,
      environment,
      release: CONFIG.clientVersion,
      service: "mobile",
      distribution:
        Capacitor.getPlatform() === "ios" ? "app-store" : "google-play",
    }),
    // The shared page code reports uncaught errors, through `report`, so that
    // desktop and mobile do it the same way. Left on, each would be sent twice.
    integrations: (defaults) =>
      defaults.filter((integration) => integration.name !== "GlobalHandlers"),
  });
  sentry = Sentry;
}

export function report(payload) {
  return sentry !== null && captureReport(sentry, payload);
}

export async function getServerInfo() {
  const { value } = await Preferences.get({ key: SERVER_URL_KEY });
  return {
    serverUrl: value ?? CONFIG.hostedGlobalWebUiUrl,
    hostedGlobalUrl: CONFIG.hostedGlobalWebUiUrl,
  };
}

export async function getWebUiUrl({ hostedGlobal }) {
  const { serverUrl, hostedGlobalUrl } = await getServerInfo();
  const asUrl = new URL(
    CONFIG.frontDoorPattern,
    hostedGlobal ? hostedGlobalUrl : serverUrl,
  );

  const deviceType = await checkDeviceType();

  asUrl.searchParams.set("clientVersion", CONFIG.clientVersion);

  if (Capacitor.getPlatform() === "ios") {
    if (deviceType === "tablet") {
      asUrl.searchParams.set("appPlatform", AppPlatform.TABLET_IOS);
    } else {
      asUrl.searchParams.set("appPlatform", AppPlatform.MOBILE_IOS);
    }
    asUrl.searchParams.set("appDistribution", AppDistribution.APP_STORE);
  } else if (Capacitor.getPlatform() === "android") {
    if (deviceType === "tablet") {
      asUrl.searchParams.set("appPlatform", AppPlatform.TABLET_ANDROID);
    } else {
      asUrl.searchParams.set("appPlatform", AppPlatform.MOBILE_ANDROID);
    }
    asUrl.searchParams.set(
      "appDistribution",
      AppDistribution.GOOGLE_PLAY_STORE,
    );
  }

  if (Capacitor.getPlatform() === "android" && !CONFIG.hasFirebase) {
    dropShellFeature(asUrl, PUSH_NOTIFICATIONS);
  }

  const deviceId = await deviceIdForServer(await ownDeviceId(), asUrl.origin);
  if (deviceId !== null) {
    asUrl.searchParams.set("deviceId", deviceId);
  }

  return asUrl.toString();
}

// Says nothing of a feature this build doesn't have after all.
function dropShellFeature(url, feature) {
  const features = url.searchParams.get("shellFeatures").split(",");
  url.searchParams.set(
    "shellFeatures",
    features.filter((it) => it !== feature).join(","),
  );
}

// The phone's own id, and not one we make and store: Android backs up what an
// app stores, so a new phone set up from the old one would have the same (ADR
// 0031). The app has to open even if the phone won't give it.
async function ownDeviceId() {
  try {
    return (await Device.getId()).identifier;
  } catch (err) {
    console.error(`Could not get the id of the device: ${err.message}`);
    return null;
  }
}

export function checkServer(input) {
  return checkServerWith(input, {
    httpGet,
    allowHttp: CONFIG.allowHttp,
    clientVersion: CONFIG.clientVersion,
  });
}

export async function pickServer(input) {
  const res = await checkServer(input);
  if (res.result === "error") {
    return res;
  }

  if (
    new URL(res.serverUrl).origin ===
    new URL(CONFIG.hostedGlobalWebUiUrl).origin
  ) {
    await Preferences.remove({ key: SERVER_URL_KEY });
  } else {
    await Preferences.set({ key: SERVER_URL_KEY, value: res.serverUrl });
  }
  window.location.href = "index.html";
  return res;
}

// CapacitorHttp goes through the native HTTP stack, so it isn't subject to
// CORS and can leave redirects unfollowed.
async function httpGet(url) {
  const response = await CapacitorHttp.get({ url, disableRedirects: true });
  return { status: response.status, headers: response.headers ?? {} };
}

async function checkDeviceType() {
  const info = await Device.getInfo();

  if (info.platform === "ios") {
    return info.model?.includes("iPad") ? "tablet" : "phone";
  } else if (info.platform === "android") {
    return isAndroidTablet() ? "tablet" : "phone";
  } else {
    return "unknown"; // Web or other platforms
  }
}

// Android's own rule: a screen at least 600dp wide on its short side is a
// tablet's (`sw600dp`). In the WebView a CSS pixel is a dp already, so the
// screen's size is not divided by the pixel ratio.
const ANDROID_TABLET_MIN_WIDTH_DP = 600;

function isAndroidTablet() {
  return (
    Math.min(window.screen.width, window.screen.height) >=
    ANDROID_TABLET_MIN_WIDTH_DP
  );
}

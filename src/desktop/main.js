import { checkServer } from "@jupiter/shell/check-server";
import { deviceIdForServer } from "@jupiter/shell/device-id";
import { config } from "dotenv";
import { BrowserWindow, app, ipcMain, shell } from "electron";
import fs from "fs";
import { randomUUID } from "node:crypto";
import path from "node:path";
import { fileURLToPath } from "url";

import { startTelemetry } from "./src/telemetry.js";

loadEnvironment();

const APP_CONFIG_PATH = "thrive.config";
// Apart from the config, which goes when the official server is picked.
const DEVICE_ID_PATH = "device-id";

const FRONTDOOR_PATTERN = process.env.FRONTDOOR_PATTERN;
const VERSION = process.env.VERSION;
const HOSTED_GLOBAL_WEBUI_URL = process.env.HOSTED_GLOBAL_WEBUI_URL;
const INITIAL_WIDTH = parseInt(process.env.INITIAL_WINDOW_WIDTH, 10);
const INITIAL_HEIGHT = parseInt(process.env.INITIAL_WINDOW_HEIGHT, 10);
const DISTRIBUTION = process.env.DISTRIBUTION;
// Plain http:// servers are only for local development. A packaged app ships
// the repo's Config.global, whose ENV is always local, so we can't go by ENV.
const ALLOW_HTTP = !app.isPackaged;
// Development runs are always aimed at a specific instance (run:desktop sets
// HOSTED_GLOBAL_WEBUI_URL), and local instances change ports between runs, so
// a server picked in one would go stale. They start on the instance they were
// given, and a server picked in them lasts only until the app quits.
const PERSIST_SERVER = app.isPackaged;

// The picked server. The official one is never saved, so with no saved
// server the app follows whatever its build points at.
let serverUrl = loadServerUrl();

// As early as it can be, as the SDK needs, and after the server is known, as
// the app reports only while it points at the official one (ADR 0026).
const telemetry = startTelemetry({
  getServerUrl: () => serverUrl,
  hostedGlobalUrl: HOSTED_GLOBAL_WEBUI_URL,
  distribution: DISTRIBUTION,
});

// What a page outside the app may open itself: the web, and mail. Anything else
// would hand a URL of the picked server's choosing to whatever app the system
// has for its scheme, `file:` included.
const EXTERNAL_PROTOCOLS = new Set(["https:", "http:", "mailto:"]);

app.whenReady().then(() => {
  const win = createWindow();
  // The window also shows the picked server's WebUI, which has the same
  // preload. All it may ask for is the picker; the rest is for the app's own
  // pages, or a server could point the app at another one, or have it probe
  // the network it is on.
  ipcMain.handle("exit", fromShellPage(handleLifecycleQuit));
  ipcMain.handle("report", handleReport);
  ipcMain.handle(
    "getWebUiUrl",
    fromShellPage((event, options) => handleGetWebUiUrl(options)),
  );
  ipcMain.handle("getServerInfo", fromShellPage(handleGetServerInfo));
  ipcMain.handle("openPicker", () => handleOpenPicker(win));
  ipcMain.handle(
    "checkServer",
    fromShellPage((event, serverUrlString) =>
      handleCheckServer(serverUrlString),
    ),
  );
  ipcMain.handle(
    "pickServer",
    fromShellPage((event, serverUrlString) =>
      handlePickServer(win, serverUrlString),
    ),
  );

  app.on("activate", () => {
    if (BrowserWindow.getAllWindows().length === 0) {
      createWindow();
    }
  });
});

app.on("window-all-closed", () => {
  app.quit();
});

function createWindow() {
  const win = new BrowserWindow({
    width: INITIAL_WIDTH,
    height: INITIAL_HEIGHT,
    show: false,
    webPreferences: {
      preload: path.join(
        path.dirname(fileURLToPath(import.meta.url)),
        "src",
        "preload.js",
      ),
    },
  });

  win.loadFile("dist/index.html");

  win.webContents.on(
    "did-fail-load",
    (event, errorCode, errorDescription, validatedURL, isMainFrame) => {
      // ERR_ABORTED (-3) means the load was superseded by another navigation,
      // and subframe failures don't take the app down, so neither is an error.
      if (!isMainFrame || errorCode === -3) {
        return;
      }

      console.error(
        "An error occurred loading the webui: ",
        errorCode,
        errorDescription,
        validatedURL,
      );
      win.loadFile("dist/error.html", {
        query: {
          reason: "navigation",
          code: String(errorCode),
          detail: errorDescription,
          url: validatedURL,
        },
      });
    },
  );
  // A server that answers with a 5xx is as broken as one that doesn't answer.
  win.webContents.on("did-navigate", (event, url, httpResponseCode) => {
    if (url.startsWith("file:") || httpResponseCode < 500) {
      return;
    }

    console.error("The webui answered with an error: ", httpResponseCode, url);
    win.loadFile("dist/error.html", {
      query: { reason: "http", code: String(httpResponseCode), url },
    });
  });
  win.webContents.setWindowOpenHandler(({ url }) => {
    if (opensExternally(url)) {
      shell.openExternal(url);
    }
    return { action: "deny" };
  });

  win.once("ready-to-show", () => {
    win.show();
  });

  return win;
}

function loadEnvironment() {
  if (app.isPackaged) {
    // If we're on MacOs
    if (process.platform === "darwin") {
      config({
        path: [
          app.getAppPath() + "/Config.project",
          app.getAppPath() + "/Config.global",
        ],
      });
    } else {
      console.error("Unsupported platform: ", process.platform);
      app.exit(1);
    }
  } else {
    config({ path: ["Config.project", "../Config.global"] });
  }
}

function appConfigPath() {
  return path.join(app.getPath("userData"), APP_CONFIG_PATH);
}

function loadServerUrl() {
  if (!PERSIST_SERVER) {
    return HOSTED_GLOBAL_WEBUI_URL;
  }

  try {
    if (fs.existsSync(appConfigPath())) {
      const config = JSON.parse(fs.readFileSync(appConfigPath(), "utf8"));
      // Older versions saved the official server too; treat that as unset.
      if (
        config.remoteHostWebUiUrl &&
        !isHostedGlobal(config.remoteHostWebUiUrl)
      ) {
        return config.remoteHostWebUiUrl;
      }
    }
  } catch (error) {
    console.error("Invalid config file", error);
  }

  return HOSTED_GLOBAL_WEBUI_URL;
}

function saveServerUrl(newServerUrl) {
  serverUrl = newServerUrl;
  if (!PERSIST_SERVER) {
    return;
  }

  if (isHostedGlobal(newServerUrl)) {
    fs.rmSync(appConfigPath(), { force: true });
  } else {
    fs.writeFileSync(
      appConfigPath(),
      JSON.stringify({ version: "v1", remoteHostWebUiUrl: newServerUrl }),
    );
  }
}

function isHostedGlobal(url) {
  return new URL(url).origin === new URL(HOSTED_GLOBAL_WEBUI_URL).origin;
}

function opensExternally(url) {
  try {
    return EXTERNAL_PROTOCOLS.has(new URL(url).protocol);
  } catch {
    return false;
  }
}

/** Whether what asks is one of the app's own pages, not a server's. */
function isShellPage(event) {
  return event.senderFrame?.url?.startsWith("file:") ?? false;
}

/** A handler that answers the app's own pages only. */
function fromShellPage(handler) {
  return (event, ...args) => {
    if (!isShellPage(event)) {
      throw new Error("Only the app's own pages may ask for that");
    }
    return handler(event, ...args);
  };
}

// Takes reports from the shell's own pages only. The picked server's WebUI
// must not be able to send events to our project.
function handleReport(event, payload) {
  if (!isShellPage(event)) {
    return false;
  }
  return telemetry.report(payload);
}

function handleLifecycleQuit() {
  app.quit();
}

async function handleGetWebUiUrl({ hostedGlobal } = {}) {
  const frontDoorUrl = await buildFrontdoor(
    hostedGlobal ? HOSTED_GLOBAL_WEBUI_URL : serverUrl,
  );
  return frontDoorUrl.toString();
}

function handleGetServerInfo() {
  return { serverUrl, hostedGlobalUrl: HOSTED_GLOBAL_WEBUI_URL };
}

function handleOpenPicker(win) {
  // The picker lives in the app itself, so it's reachable even when the
  // picked server is down.
  win.loadFile("dist/pick-server.html");
}

function handleCheckServer(serverUrlString) {
  return checkServerFromMain(serverUrlString);
}

async function handlePickServer(win, serverUrlString) {
  const res = await checkServerFromMain(serverUrlString);
  if (res.result === "error") {
    return res;
  }

  saveServerUrl(res.serverUrl);
  win.loadURL((await buildFrontdoor(res.serverUrl)).toString());
  return res;
}

function checkServerFromMain(serverUrlString) {
  return checkServer(serverUrlString, {
    httpGet,
    allowHttp: ALLOW_HTTP,
    clientVersion: VERSION,
  });
}

// Node's fetch, with redirects left unfollowed so the check can see them.
async function httpGet(url) {
  const response = await fetch(url, { redirect: "manual" });
  return {
    status: response.status,
    headers: Object.fromEntries(response.headers),
  };
}

async function buildFrontdoor(remoteHostWebUiUrl) {
  const frontDoorUrl = new URL(FRONTDOOR_PATTERN, remoteHostWebUiUrl);
  frontDoorUrl.searchParams.set("clientVersion", VERSION);
  frontDoorUrl.searchParams.set("initialWindowWidth", INITIAL_WIDTH);
  frontDoorUrl.searchParams.set("appDistribution", DISTRIBUTION);
  const deviceId = await deviceIdForServer(ownDeviceId(), frontDoorUrl.origin);
  if (deviceId !== null) {
    frontDoorUrl.searchParams.set("deviceId", deviceId);
  }
  return frontDoorUrl;
}

// The random id of this install, made the first time it is asked for (ADR 0031).
// The app has to open even if it can't be read or kept.
function ownDeviceId() {
  const file = path.join(app.getPath("userData"), DEVICE_ID_PATH);
  try {
    if (fs.existsSync(file)) {
      const saved = fs.readFileSync(file, "utf8").trim();
      if (saved !== "") {
        return saved;
      }
    }

    const made = randomUUID();
    fs.writeFileSync(file, made);
    return made;
  } catch (error) {
    console.error("Could not read or save the device id", error);
    return null;
  }
}

import * as adapter from "#adapter";

import { ErrorReason, errorPageUrl } from "../lib/errors.js";
import { SHELL_CONFIG } from "./shell.js";

document.addEventListener("DOMContentLoaded", async () => {
  let webUiUrl;
  try {
    // No adapter.init() here: it hides the splash screen, and this page only
    // passes through on the way to the server. The app hides the splash once
    // its first page has loaded, so the person never sees this page or the
    // frontdoor redirects behind it (see routes/app.tsx in the WebUI).
    const hostedGlobal =
      new URLSearchParams(window.location.search).get("hostedGlobal") ===
      "true";
    webUiUrl = await adapter.getWebUiUrl({ hostedGlobal });
    document.getElementById("server").textContent = new URL(webUiUrl).origin;
  } catch (err) {
    console.error(`Error preparing to load: ${err.message}`);
    window.location.replace(
      errorPageUrl({ reason: ErrorReason.LOAD_FAILED, detail: err.message }),
    );
    return;
  }

  // Leaving for the server unloads this page and with it the timer, so the
  // timer only fires if the server never answers. Connection failures and
  // server errors are caught by the native layer, which shows the error page.
  window.location.href = webUiUrl;
  setTimeout(() => {
    window.location.replace(
      errorPageUrl({
        reason: ErrorReason.TIMEOUT,
        detail: Math.round(SHELL_CONFIG.loadTimeoutMs / 1000),
        url: webUiUrl,
      }),
    );
  }, SHELL_CONFIG.loadTimeoutMs);
});

// The adapter the shell's pages talk to in a test, in place of an app's
// (`pages/shell.js` says what one exports). Each call is a mock the test sets
// up; `reset` puts back what a fresh app would answer.
import { vi } from "vitest";

export let canExit = false;

export const init = vi.fn();
export const exit = vi.fn();
export const getServerInfo = vi.fn();
export const getWebUiUrl = vi.fn();
export const checkServer = vi.fn();
export const pickServer = vi.fn();
export const report = vi.fn();

export const OFFICIAL = "https://app.example.org";

export function reset({ serverUrl = OFFICIAL, exitable = false } = {}) {
  canExit = exitable;
  for (const call of [
    init,
    exit,
    getServerInfo,
    getWebUiUrl,
    checkServer,
    pickServer,
    report,
  ]) {
    call.mockReset();
  }
  init.mockResolvedValue(undefined);
  getServerInfo.mockResolvedValue({ serverUrl, hostedGlobalUrl: OFFICIAL });
  checkServer.mockResolvedValue({ result: "ok", serverUrl });
  report.mockResolvedValue(true);
}

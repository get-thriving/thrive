// @vitest-environment node
import { PassThrough } from "stream";

import type { EntryContext } from "react-router";
import { UNSAFE_ErrorResponseImpl } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";

import handleRequest, { handleError, streamTimeout } from "~/entry.server";
import { commitSession, getSession } from "~/sessions";

const mocks = vi.hoisted(() => ({
  render: vi.fn(),
  abort: vi.fn(),
  reportToSentry: vi.fn(),
  captureException: vi.fn(),
  registerApiClients: vi.fn(),
}));

vi.mock("react-dom/server", () => ({
  renderToPipeableStream: mocks.render,
}));
vi.mock("@sentry/react-router", () => ({
  createSentryHandleError: () => mocks.reportToSentry,
  captureException: mocks.captureException,
}));
vi.mock("@jupiter/core/infra/api-clients.server", () => ({
  registerApiClients: mocks.registerApiClients,
}));
vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    universe: "u",
    env: "local",
    instance: "i",
    hosting: "local",
    version: "1.2.3",
  },
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    webApiServerUrl: "http://webapi:8004",
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

// Before the setup resets the mocks for the first test.
const registered = mocks.registerApiClients.mock.calls;

interface RenderOptions {
  onShellReady(): void;
  onShellError(error: unknown): void;
  onError(error: unknown): void;
}

/** Renders as React would: the options it was given, and the body it pipes. */
function rendering(then: (options: RenderOptions) => void) {
  mocks.render.mockImplementation((_element, options: RenderOptions) => {
    queueMicrotask(() => then(options));
    return {
      pipe: (body: PassThrough) => body.end("<html></html>"),
      abort: mocks.abort,
    };
  });
}

function request(path: string) {
  return handleRequest(
    new Request(`http://localhost${path}`),
    200,
    new Headers(),
    {} as EntryContext,
  );
}

describe("the server's entry to the WebUI", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  describe("the API clients it builds", () => {
    const adapter = () => registered[0][0];

    it("read the front door cookie and send a guest to log in", () => {
      expect(registered).toHaveLength(1);
      expect(adapter()).toMatchObject({
        webApiServerUrl: "http://webapi:8004",
        readsFrontDoorCookie: true,
        loginPath: "/app/lifecycle/login/local/login",
      });
    });

    it("use the auth token of the session", async () => {
      const session = await getSession(null);
      session.set(AUTH_TOKEN_NAME, { auth_token_str: "t" });
      const cookie = (await commitSession(session)).split(";")[0];

      expect(
        await adapter().getAuthToken(
          new Request("http://localhost/app", { headers: { Cookie: cookie } }),
        ),
      ).toEqual({ auth_token_str: "t" });
    });

    it("have no auth token for a guest", async () => {
      expect(
        await adapter().getAuthToken(new Request("http://localhost/app")),
      ).toBeUndefined();
    });
  });

  describe("a page", () => {
    beforeEach(() => {
      mocks.render.mockReset();
    });

    it("is rendered in UTF-8, saying which instance served it", async () => {
      rendering((options) => options.onShellReady());

      const response = (await request("/app/workspace")) as Response;

      expect(response.status).toBe(200);
      expect(Object.fromEntries(response.headers)).toMatchObject({
        "content-type": "text/html; charset=utf-8",
        "x-frame-options": "DENY",
      });
      expect([...response.headers.values()]).toEqual(
        expect.arrayContaining(["u", "local", "i", "1.2.3"]),
      );
      expect(await response.text()).toBe("<html></html>");
    });

    it("is a 500 when a part of it failed before the shell was ready", async () => {
      const failure = new Error("boom");
      vi.spyOn(console, "error").mockImplementation(() => undefined);
      rendering((options) => {
        options.onError(failure);
        options.onShellReady();
      });

      const response = (await request("/app/workspace")) as Response;

      expect(response.status).toBe(500);
      expect(mocks.captureException).toHaveBeenCalledWith(failure);
    });

    it("fails when even the shell could not be rendered", async () => {
      const failure = new Error("boom");
      rendering((options) => options.onShellError(failure));

      await expect(request("/app/workspace")).rejects.toBe(failure);
    });

    it("gives up on a render that takes too long", async () => {
      vi.useFakeTimers();
      mocks.render.mockReturnValue({ pipe: vi.fn(), abort: mocks.abort });

      void request("/app/workspace");
      await vi.advanceTimersByTimeAsync(streamTimeout + 1000);

      expect(mocks.abort).toHaveBeenCalled();
    });
  });

  describe("an error of a loader, an action or a render", () => {
    it("goes to Sentry", () => {
      const failure = new Error("boom");
      const args = { request: new Request("http://localhost/app/x") };

      handleError(failure, args as never);

      expect(mocks.reportToSentry).toHaveBeenCalledWith(failure, args);
    });

    it("only goes to the log when it is a page that is not there", () => {
      const warn = vi
        .spyOn(console, "warn")
        .mockImplementation(() => undefined);
      mocks.reportToSentry.mockReset();

      handleError(new UNSAFE_ErrorResponseImpl(404, "Not Found", null), {
        request: new Request("http://localhost/app/x?token=secret"),
      } as never);

      expect(mocks.reportToSentry).not.toHaveBeenCalled();
      expect(warn).toHaveBeenCalledWith("GET /app/x: 404 Not Found");
    });
  });
});

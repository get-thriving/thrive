// @vitest-environment node
import { PassThrough } from "stream";

import type { EntryContext } from "react-router";
import { UNSAFE_ErrorResponseImpl } from "react-router";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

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
  SERVICE_PROPERTIES: { webApiServerUrl: "http://webapi:8004" },
}));

import handleRequest, { handleError, streamTimeout } from "~/entry.server";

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

describe("the server's entry to the published site", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("builds API clients that read no front door cookie", () => {
    expect(registered).toEqual([
      [{ webApiServerUrl: "http://webapi:8004", readsFrontDoorCookie: false }],
    ]);
  });

  it.each(["/", "/favicon.ico", "/publisher"])(
    "answers %s, outside the basename, with a plain not found",
    async (path) => {
      const response = (await request(path)) as Response;

      expect(mocks.render).not.toHaveBeenCalled();
      expect(response.headers.get("Content-Type")).toBe(
        "text/plain; charset=utf-8",
      );
      expect(await response.text()).toBe("Not Found");
    },
  );

  describe("a page under the basename", () => {
    beforeEach(() => {
      mocks.render.mockReset();
    });

    it("is rendered in UTF-8, saying which instance served it", async () => {
      rendering((options) => options.onShellReady());

      const response = (await request("/PUBLISH/metric/ext")) as Response;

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

      const response = (await request("/publish/metric/ext")) as Response;

      expect(response.status).toBe(500);
      expect(mocks.captureException).toHaveBeenCalledWith(failure);
    });

    it("fails when even the shell could not be rendered", async () => {
      const failure = new Error("boom");
      rendering((options) => options.onShellError(failure));

      await expect(request("/publish/metric/ext")).rejects.toBe(failure);
    });

    it("gives up on a render that takes too long", async () => {
      vi.useFakeTimers();
      mocks.render.mockReturnValue({ pipe: vi.fn(), abort: mocks.abort });

      void request("/publish/metric/ext");
      await vi.advanceTimersByTimeAsync(streamTimeout + 1000);

      expect(mocks.abort).toHaveBeenCalled();
    });
  });

  describe("an error of a loader, an action or a render", () => {
    it("goes to Sentry", () => {
      const failure = new Error("boom");
      const args = { request: new Request("http://localhost/publish/x") };

      handleError(failure, args as never);

      expect(mocks.reportToSentry).toHaveBeenCalledWith(failure, args);
    });

    it("only goes to the log when it is a page that is not there", () => {
      const warn = vi
        .spyOn(console, "warn")
        .mockImplementation(() => undefined);
      mocks.reportToSentry.mockReset();

      handleError(new UNSAFE_ErrorResponseImpl(404, "Not Found", null), {
        request: new Request("http://localhost/publish/x?token=secret"),
      } as never);

      expect(mocks.reportToSentry).not.toHaveBeenCalled();
      expect(warn).toHaveBeenCalledWith("GET /publish/x: 404 Not Found");
    });
  });
});

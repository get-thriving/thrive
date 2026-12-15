import { describe, expect, it } from "vitest";

import {
  buildSentryOptions,
  captureReport,
  describeShellFailure,
  isOfficialServer,
  reportingEnabled,
  sanitizeReport,
  scrubEvent,
  telemetryBuildConfig,
} from "./telemetry.js";

const OFFICIAL = "https://app.get-thriving.com";
const DSN = "https://key@o1.ingest.sentry.io/2";

function fakeSentry() {
  const sent = { exceptions: [], messages: [] };
  return {
    sent,
    captureException: (error) => sent.exceptions.push(error),
    captureMessage: (message, context) =>
      sent.messages.push({ message, context }),
  };
}

describe("who is reported for", () => {
  it("knows the official server by its origin", () => {
    expect(isOfficialServer(`${OFFICIAL}/app/workspace`, OFFICIAL)).toBe(true);
    expect(isOfficialServer("https://thrive.example.org", OFFICIAL)).toBe(
      false,
    );
    expect(isOfficialServer("not a url", OFFICIAL)).toBe(false);
  });

  it("reports for the official server with a DSN", () => {
    expect(
      reportingEnabled({
        dsn: DSN,
        serverUrl: OFFICIAL,
        hostedGlobalUrl: OFFICIAL,
      }),
    ).toBe(true);
  });

  it("never reports for a self-hosted server", () => {
    expect(
      reportingEnabled({
        dsn: DSN,
        serverUrl: "https://thrive.example.org",
        hostedGlobalUrl: OFFICIAL,
      }),
    ).toBe(false);
  });

  it.each([undefined, "", "   "])("never reports without a DSN (%j)", (dsn) => {
    expect(
      reportingEnabled({
        dsn,
        serverUrl: OFFICIAL,
        hostedGlobalUrl: OFFICIAL,
      }),
    ).toBe(false);
  });
});

describe("options", () => {
  it("tag the service and the distribution, and send no PII", () => {
    const options = buildSentryOptions({
      dsn: DSN,
      environment: "production",
      release: "1.3.3",
      service: "desktop",
      distribution: "mac-store",
    });

    expect(options.dataCollection).toMatchObject({
      // Off, this also keeps Sentry from recording the sender's address.
      userInfo: false,
      cookies: false,
      httpHeaders: { request: false, response: false },
      httpBodies: [],
      urlQueryParams: false,
      stackFrameVariables: false,
    });
    expect(options.release).toBe("1.3.3");
    expect(options.environment).toBe("production");
    expect(options.initialScope.tags).toEqual({
      service: "desktop",
      distribution: "mac-store",
    });
    expect(options.beforeSend).toBe(scrubEvent);
  });
});

describe("scrubbing", () => {
  it("drops what identifies a person or a machine", () => {
    const event = scrubEvent({
      server_name: "janes-macbook",
      user: { ip_address: "1.2.3.4" },
      request: {
        url: "file:///Users/jane/App/dist/error.html?url=https%3A%2F%2Fx&token=T",
        query_string: "token=T",
        cookies: { a: "b" },
        data: "body",
        headers: { Referer: "r", Cookie: "c", Accept: "*/*" },
      },
      breadcrumbs: [
        { category: "console", message: "something private" },
        {
          category: "navigation",
          data: { from: "a.html?x=1", to: "b.html#y" },
        },
      ],
    });

    expect(event.server_name).toBeUndefined();
    expect(event.user).toBeUndefined();
    expect(event.request.url).toBe("file:///Users/jane/App/dist/error.html");
    expect(event.request.query_string).toBeUndefined();
    expect(event.request.cookies).toBeUndefined();
    expect(event.request.data).toBeUndefined();
    expect(event.request.headers).toEqual({ Accept: "*/*" });
    expect(event.breadcrumbs).toEqual([
      { category: "navigation", data: { from: "a.html", to: "b.html" } },
    ]);
  });

  it("copes with an event that has none of it", () => {
    expect(scrubEvent({ message: "x" })).toEqual({ message: "x" });
  });
});

describe("what a page may ask to have reported", () => {
  it("is cut to size", () => {
    const report = sanitizeReport({
      type: "error",
      name: "TypeError",
      message: "m".repeat(5000),
      stack: "s".repeat(50000),
      extra: "ignored",
    });

    expect(report.message).toHaveLength(500);
    expect(report.stack).toHaveLength(8000);
    expect(report).not.toHaveProperty("extra");
  });

  it.each([null, undefined, "text", 3, {}, { type: "other" }, []])(
    "refuses %j",
    (payload) => {
      expect(sanitizeReport(payload)).toBeNull();
    },
  );

  it("does not trust the types of the fields", () => {
    const report = sanitizeReport({
      type: "error",
      name: { toString: () => "x" },
      message: ["a"],
      stack: 7,
    });

    expect(report.name).toBe("Error");
    expect(report.message).toBe("");
    expect(report.stack).toBe("7");
  });
});

describe("server failures", () => {
  it("reports a 5xx by its code, as one issue per code", () => {
    const failure = describeShellFailure({ reason: "http", code: "503" });

    expect(failure.message).toContain("503");
    expect(failure.fingerprint).toEqual(["shell-failure", "http", "503"]);
  });

  it("reports a load that could not start", () => {
    const failure = describeShellFailure({
      reason: "load-failed",
      detail: "boom",
    });

    expect(failure.message).toContain("boom");
    expect(failure.fingerprint).toEqual(["shell-failure", "load-failed"]);
  });

  it.each(["timeout", "navigation", "", "unknown"])(
    "leaves %j out, as it is as likely the person's network",
    (reason) => {
      expect(describeShellFailure({ reason })).toBeNull();
    },
  );
});

describe("captureReport", () => {
  it("sends an error with its name and stack", () => {
    const sentry = fakeSentry();

    const sent = captureReport(sentry, {
      type: "error",
      name: "TypeError",
      message: "x is not a function",
      stack: "TypeError: x\n    at f (file:///a.js:1:1)",
    });

    expect(sent).toBe(true);
    const [error] = sentry.sent.exceptions;
    expect(error.name).toBe("TypeError");
    expect(error.message).toBe("x is not a function");
    expect(error.stack).toContain("at f");
  });

  it("sends a server failure as an error-level message", () => {
    const sentry = fakeSentry();

    captureReport(sentry, { type: "failure", reason: "http", code: "502" });

    expect(sentry.sent.messages).toEqual([
      {
        message: "The official server answered with an error (HTTP 502)",
        context: {
          level: "error",
          fingerprint: ["shell-failure", "http", "502"],
        },
      },
    ]);
  });

  it("sends nothing for a failure that is not the server's, or for junk", () => {
    const sentry = fakeSentry();

    expect(captureReport(sentry, { type: "failure", reason: "timeout" })).toBe(
      false,
    );
    expect(captureReport(sentry, "junk")).toBe(false);
    expect(sentry.sent).toEqual({ exceptions: [], messages: [] });
  });
});

describe("the telemetry a build bakes in", () => {
  it("is the DSN of a production build", () => {
    expect(
      telemetryBuildConfig({
        dsn: ` ${DSN}\n`,
        environment: "production",
        isProduction: true,
        variable: "SENTRY_DSN_MOBILE",
      }),
    ).toEqual({ dsn: DSN, environment: "production" });
  });

  it.each([undefined, "", "  "])(
    "refuses a production build without one (%j), naming where to set it",
    (dsn) => {
      expect(() =>
        telemetryBuildConfig({
          dsn,
          environment: "production",
          isProduction: true,
          variable: "SENTRY_DSN_MOBILE",
        }),
      ).toThrow(/SENTRY_DSN_MOBILE/);
    },
  );

  it("reports nothing from a development build, even with a DSN", () => {
    expect(
      telemetryBuildConfig({
        dsn: DSN,
        environment: "local",
        isProduction: false,
        variable: "SENTRY_DSN_MOBILE",
      }),
    ).toEqual({ dsn: "", environment: "local" });
  });
});

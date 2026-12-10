import type { Breadcrumb, ErrorEvent, Log } from "@sentry/react-router";
import { describe, expect, it } from "vitest";

import {
  scrubBreadcrumb,
  scrubEvent,
  scrubLog,
  stripQuery,
} from "#/core/infra/sentry/sentry-scrub.mjs";

describe("stripQuery", () => {
  it("drops the query string and the fragment", () => {
    expect(stripQuery("https://app.test/cb?code=abc&state=x#frag")).toBe(
      "https://app.test/cb",
    );
    expect(stripQuery("/app/search?q=dear%20diary")).toBe("/app/search");
  });

  it("leaves a URL without one alone", () => {
    expect(stripQuery("https://app.test/journal/1")).toBe(
      "https://app.test/journal/1",
    );
  });
});

describe("scrubEvent", () => {
  it("drops request content and credentials, and keeps the rest", () => {
    const event = {
      type: undefined,
      request: {
        url: "https://app.test/journal?token=s3cr3t",
        method: "POST",
        data: { text: "dear diary" },
        cookies: { session: "s3cr3t" },
        query_string: "token=s3cr3t",
        headers: {
          Authorization: "Bearer s3cr3t",
          Cookie: "session=s3cr3t",
          Referer: "https://app.test/search?q=private",
          "User-Agent": "tests",
        },
      },
      user: { ip_address: "203.0.113.7" },
    } satisfies ErrorEvent;

    const scrubbed = scrubEvent(event);

    expect(scrubbed.request).toEqual({
      url: "https://app.test/journal",
      method: "POST",
      headers: { "User-Agent": "tests" },
    });
    expect(scrubbed.user).toBeUndefined();
  });

  it("keeps the id of the user and nothing else about them", () => {
    const scrubbed = scrubEvent({
      type: undefined,
      user: {
        id: 7,
        email: "someone@example.com",
        username: "someone",
        ip_address: "203.0.113.7",
      },
    });

    expect(scrubbed.user).toEqual({ id: "7" });
  });

  it("copes with an event that has no request", () => {
    expect(scrubEvent({ type: undefined })).toEqual({ type: undefined });
  });
});

describe("scrubBreadcrumb", () => {
  it("drops what the console printed", () => {
    const breadcrumb: Breadcrumb = {
      category: "console",
      message: "saved: dear diary",
    };

    expect(scrubBreadcrumb(breadcrumb)).toBeNull();
  });

  it("drops the query of the URLs it records", () => {
    const fetched: Breadcrumb = {
      category: "fetch",
      data: { url: "/app/api?token=s3cr3t", method: "GET" },
    };
    const navigated: Breadcrumb = {
      category: "navigation",
      data: { from: "/a?x=1", to: "/b?y=2#z" },
    };

    expect(scrubBreadcrumb(fetched)?.data).toEqual({
      url: "/app/api",
      method: "GET",
    });
    expect(scrubBreadcrumb(navigated)?.data).toEqual({ from: "/a", to: "/b" });
  });

  it("keeps a breadcrumb with no data", () => {
    const click: Breadcrumb = { category: "ui.click", message: "button.save" };

    expect(scrubBreadcrumb(click)).toEqual(click);
  });
});

describe("scrubLog", () => {
  it("takes the query string out of the URLs in the message", () => {
    const log: Log = {
      level: "error",
      message:
        'Failed to load https://app.test/cb?code=abc&state=x and "/app/search?q=dear%20diary" too',
    };

    expect(scrubLog(log).message).toBe(
      'Failed to load https://app.test/cb and "/app/search" too',
    );
  });

  it("leaves a message without a query alone", () => {
    const log: Log = {
      level: "warn",
      message: "Failed to load release manifest",
    };

    expect(scrubLog(log).message).toBe("Failed to load release manifest");
  });

  it("drops the arguments the message was built from, and keeps the rest", () => {
    const log: Log = {
      level: "error",
      message: "Native link failed",
      attributes: {
        "sentry.message.template": "Native %s link failed",
        "sentry.message.parameter.0": "google",
        "user.id": "7",
      },
    };

    expect(scrubLog(log).attributes).toEqual({
      "sentry.message.template": "Native %s link failed",
      "user.id": "7",
    });
  });
});

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  heartbeatMonitorSlug,
  startLiveness,
} from "#/core/infra/sentry/sentry-liveness.mjs";

type CheckInRecord = {
  checkIn: { monitorSlug: string; status: string };
  config: { schedule: object; checkinMargin: number };
};

function fakeSentry() {
  return {
    messages: [] as { message: string; context: object }[],
    checkIns: [] as CheckInRecord[],
    captureMessage(message: string, context: object) {
      this.messages.push({ message, context });
    },
    captureCheckIn(checkIn: object, config: object) {
      this.checkIns.push({ checkIn, config } as CheckInRecord);
    },
  };
}

describe("startLiveness", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    vi.useRealTimers();
  });

  it("sends one canary at once, an info event that is not a failure", () => {
    const sentry = fakeSentry();

    const stop = startLiveness(sentry, { service: "webui", release: "1.3.3" });
    stop();

    expect(sentry.messages).toEqual([
      {
        message: "canary: webui 1.3.3 started",
        context: {
          level: "info",
          fingerprint: ["canary", "webui"],
          tags: { canary: "true" },
        },
      },
    ]);
  });

  it("checks in at once and then on every interval", () => {
    const sentry = fakeSentry();

    const stop = startLiveness(sentry, {
      service: "published",
      release: "1.3.3",
      intervalMs: 300_000,
    });
    expect(sentry.checkIns).toHaveLength(1);
    vi.advanceTimersByTime(300_000 * 3);
    stop();

    expect(sentry.checkIns).toHaveLength(4);
    for (const { checkIn, config } of sentry.checkIns) {
      expect(checkIn).toEqual({
        monitorSlug: "heartbeat-published",
        status: "ok",
      });
      expect(config.schedule).toEqual({
        type: "interval",
        value: 5,
        unit: "minute",
      });
      expect(config.checkinMargin).toBeGreaterThanOrEqual(1);
    }
  });

  it("stops checking in when told to", () => {
    const sentry = fakeSentry();

    const stop = startLiveness(sentry, {
      service: "webui",
      release: "1",
      intervalMs: 60_000,
    });
    stop();
    vi.advanceTimersByTime(600_000);

    expect(sentry.checkIns).toHaveLength(1);
  });

  it("survives a check-in that fails, and keeps going", () => {
    const sentry = fakeSentry();
    let calls = 0;
    sentry.captureCheckIn = (checkIn: object, config: object) => {
      calls += 1;
      if (calls === 2) {
        throw new Error("transport down");
      }
      sentry.checkIns.push({ checkIn, config } as CheckInRecord);
    };
    const error = vi.spyOn(console, "error").mockImplementation(() => {});

    const stop = startLiveness(sentry, {
      service: "webui",
      release: "1",
      intervalMs: 60_000,
    });
    vi.advanceTimersByTime(60_000 * 2);
    stop();

    expect(sentry.checkIns).toHaveLength(2);
    expect(error).toHaveBeenCalledOnce();
  });
});

describe("heartbeatMonitorSlug", () => {
  it("is the name the Python services use, by service", () => {
    expect(heartbeatMonitorSlug("webapi-srv")).toBe("heartbeat-webapi-srv");
  });
});

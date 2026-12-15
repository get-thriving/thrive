import { spawnSync } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  DEFAULT_TRACES_SAMPLE_RATE,
  isHealthCheck,
  isPackageManagerProcess,
  parseTracesSampleRate,
  readRelease,
  rewriteBuildFrame,
  serverBundleDist,
  startLiveness,
  tracePropagationTargets,
} from "#/core/infra/telemetry/sentry/sentry-server";

describe("isPackageManagerProcess", () => {
  it.each([
    "/usr/local/lib/node_modules/npm/bin/npx-cli.js",
    "/usr/local/lib/node_modules/npm/bin/npm-cli.js",
    "/home/u/.nvm/versions/node/v22/bin/npx",
    "C:\\Program Files\\nodejs\\node_modules\\npm\\bin\\npx-cli.js",
    "/usr/lib/node_modules/pnpm/bin/pnpm.cjs",
  ])("is true for %s", (script) => {
    expect(isPackageManagerProcess(script)).toBe(true);
  });

  it.each([
    "/app/node_modules/.bin/react-router-serve",
    "/app/node_modules/@react-router/serve/bin.js",
    "/app/src/webui/build/server/index.js",
    undefined,
  ])("is false for the server, %s", (script) => {
    expect(isPackageManagerProcess(script)).toBe(false);
  });
});

function configGlobal(contents: string): string {
  const path = join(mkdtempSync(join(tmpdir(), "config-")), "Config.global");
  writeFileSync(path, contents);
  return path;
}

describe("readRelease", () => {
  it("takes the version from the environment first", () => {
    expect(
      readRelease({ VERSION: "2.0.0" }, configGlobal("VERSION=1.3.3\n")),
    ).toBe("2.0.0");
  });

  it("falls back to Config.global, which the server reads only later", () => {
    expect(
      readRelease({ VERSION: " " }, configGlobal("A=1\nVERSION=1.3.3\nB=2\n")),
    ).toBe("1.3.3");
  });

  it("is undefined where there is none", () => {
    expect(readRelease({}, "/nonexistent/Config.global")).toBeUndefined();
  });
});

function bundle(contents: string): string {
  const dir = mkdtempSync(join(tmpdir(), "bundle-"));
  const path = join(dir, "index.js");
  writeFileSync(path, contents);
  return path;
}

describe("serverBundleDist", () => {
  it("is the same for the same bytes, wherever they are", () => {
    expect(serverBundleDist(bundle("export default 1;"))).toBe(
      serverBundleDist(bundle("export default 1;")),
    );
  });

  it("differs when a byte does, so a different build finds no map", () => {
    expect(serverBundleDist(bundle("export default 1;"))).not.toBe(
      serverBundleDist(bundle("export default 2;")),
    );
  });

  it("is short enough for Sentry's dist, which takes 64 characters", () => {
    expect(serverBundleDist(bundle("x"))).toMatch(/^[0-9a-f]{32}$/);
  });

  it("is nothing when there is no bundle, as in development", () => {
    expect(serverBundleDist("/nonexistent/index.js")).toBeUndefined();
  });
});

describe("rewriteBuildFrame", () => {
  const buildDir = join(mkdtempSync(join(tmpdir(), "app-")), "build");
  mkdirSync(join(buildDir, "server"), { recursive: true });
  const inBuild = join(buildDir, "server", "index.js");

  it("names a frame in the build by its place in it", () => {
    expect(
      rewriteBuildFrame({ filename: inBuild, lineno: 3 }, buildDir),
    ).toEqual({ filename: "app:///server/index.js", lineno: 3 });
  });

  it("reads the file URLs that ES modules have", () => {
    expect(
      rewriteBuildFrame({ filename: pathToFileURL(inBuild).href }, buildDir)
        .filename,
    ).toBe("app:///server/index.js");
  });

  it("leaves the frames outside the build as they are", () => {
    const outside = { filename: "/app/node_modules/react/index.js" };
    const sibling = { filename: `${buildDir}-old/server/index.js` };

    expect(rewriteBuildFrame(outside, buildDir)).toBe(outside);
    expect(rewriteBuildFrame(sibling, buildDir)).toBe(sibling);
    expect(rewriteBuildFrame({}, buildDir)).toEqual({});
  });
});

describe("parseTracesSampleRate", () => {
  it("is a small share unless the deployment says otherwise", () => {
    expect(parseTracesSampleRate(undefined)).toBe(DEFAULT_TRACES_SAMPLE_RATE);
    expect(parseTracesSampleRate("  ")).toBe(DEFAULT_TRACES_SAMPLE_RATE);
    expect(DEFAULT_TRACES_SAMPLE_RATE).toBeLessThanOrEqual(0.05);
  });

  it("takes what it is given, zero included", () => {
    expect(parseTracesSampleRate("0.1")).toBe(0.1);
    expect(parseTracesSampleRate("0")).toBe(0);
    expect(parseTracesSampleRate("1")).toBe(1);
  });

  it.each(["abc", "-0.1", "1.5", "NaN", "Infinity"])(
    "stops the start for %s, rather than guess",
    (raw) => {
      expect(() => parseTracesSampleRate(raw)).toThrow(
        /SENTRY_TRACES_SAMPLE_RATE/,
      );
    },
  );
});

describe("tracePropagationTargets", () => {
  it("is the WebAPI and no one else", () => {
    expect(
      tracePropagationTargets({
        WEBAPI_SERVER_HOST: "jupiter-webapi-srv",
        WEBAPI_URL: "https://webapi.infra.get-thriving.com",
      }),
    ).toEqual(["jupiter-webapi-srv", "https://webapi.infra.get-thriving.com"]);
  });

  it("is no one where there is no WebAPI to tell, rather than everyone", () => {
    expect(tracePropagationTargets({})).toEqual([]);
    expect(
      tracePropagationTargets({ WEBAPI_SERVER_HOST: " ", WEBAPI_URL: "" }),
    ).toEqual([]);
  });
});

describe("isHealthCheck", () => {
  it("is the health paths of both servers, query or not", () => {
    expect(isHealthCheck("/healthz")).toBe(true);
    expect(isHealthCheck("/publish/healthz")).toBe(true);
    expect(isHealthCheck("/healthz?probe=1")).toBe(true);
  });

  it("is not a page", () => {
    expect(isHealthCheck("/app/workspace")).toBe(false);
    expect(isHealthCheck("/healthzz")).toBe(false);
  });
});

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

describe("instrument.server.ts", () => {
  function runWith(env: NodeJS.ProcessEnv) {
    return spawnSync(
      process.execPath,
      [
        "--import",
        pathToFileURL(join(import.meta.dirname, "instrument.server.ts")).href,
        "--eval",
        "console.log('served')",
      ],
      { env: { PATH: process.env.PATH, ...env }, encoding: "utf8" },
    );
  }

  it("is loaded by Node as it is, with nothing built", () => {
    // Types that cannot be erased, or an import Node cannot resolve, pass the
    // type checker and stop both servers from starting.
    const { status, stdout, stderr } = runWith({ TELEMETRY: "local" });

    expect(stderr).toBe("");
    expect(stdout.trim()).toBe("served");
    expect(status).toBe(0);
  });

  it("refuses to start with Sentry and no DSN", () => {
    const { status, stderr } = runWith({ TELEMETRY: "sentry" });

    expect(status).not.toBe(0);
    expect(stderr).toContain("needs a SENTRY_DSN");
  });
});

describe("sentry-shared.ts", () => {
  it("has nothing of Node's, as it is in the browser's bundle", () => {
    const source = readFileSync(
      join(import.meta.dirname, "sentry-shared.ts"),
      "utf8",
    );

    expect(source).not.toMatch(/(from|import\() ?"node:/);
    expect(source).not.toContain("sentry-server");
  });
});

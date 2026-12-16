// What the WebUI's and the published pages' servers need to report to Sentry, on
// top of what they share with the browser (ADR 0026).
//
// It has no effect when it is imported, unlike `instrument.server.ts`, which uses
// it, so the server's config and CI's upload of the source maps can import it
// too. Node loads it as it is, with nothing built, so it only has TypeScript
// whose types can be erased, and imports by file name.

import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { relative, sep } from "node:path";
import { fileURLToPath } from "node:url";

import { stripQuery } from "./sentry-shared.ts";

/**
 * Whether this is the package manager's own process, the `npx` that starts the
 * server, as opposed to the server it starts. `NODE_OPTIONS` reaches both, and
 * only the server should report: the other would send a second canary and keep
 * checking in for as long as the server runs, which would hide it dying. The
 * `script` is `process.argv[1]`.
 */
export function isPackageManagerProcess(script: string | undefined): boolean {
  return /[\\/]npm[\\/](bin|lib)[\\/]|[\\/](npx|npm|pnpm|yarn)(-cli)?(\.c?js)?$/.test(
    script ?? "",
  );
}

/**
 * The release the events carry, and the source maps are uploaded under: the
 * app's version, from `VERSION` in the environment, or else in `Config.global`,
 * where the server reads it from. Sentry starts before the server has loaded
 * `Config.global`, so it is read here.
 */
export function readRelease(
  env: NodeJS.ProcessEnv,
  configGlobal: string,
): string | undefined {
  const fromEnv = (env.VERSION ?? "").trim();
  if (fromEnv !== "") {
    return fromEnv;
  }
  try {
    const match = /^VERSION=(.+)$/m.exec(readFileSync(configGlobal, "utf8"));
    return match === null ? undefined : match[1].trim();
  } catch {
    return undefined;
  }
}

/** What the frames of the build are named under, and the maps uploaded as. */
const BUILD_FRAMES_PREFIX = "app:///";

/**
 * The `dist` of a server bundle, the path of `build/server/index.js`: the start
 * of the SHA-256 of its bytes, or nothing when there is no bundle to read.
 *
 * The maps are uploaded by CI from a build of its own, which makes the same
 * bytes as the one that is deployed, and matched by release and file name. The
 * browser's files have a hash of their content in their names, so a build that
 * differs has other names and finds no map. The server's bundle is always
 * `server/index.js`, and the release is the same for every deploy between two
 * versions, so it carries the hash instead: the server works it out from its own
 * bundle when it starts, and CI from the one it built. Where they differ, the
 * server's errors are shown minified rather than against the wrong map.
 */
export function serverBundleDist(bundle: string): string | undefined {
  try {
    return createHash("sha256")
      .update(readFileSync(bundle))
      .digest("hex")
      .slice(0, 32);
  } catch {
    return undefined;
  }
}

/**
 * Names a stack frame that is in the app's `build` directory, an absolute path,
 * `app:///server/index.js` rather than by where the build happens to be on disk,
 * which is not the same in CI, in the image and on a developer's machine.
 */
export function rewriteBuildFrame<Frame extends { filename?: string }>(
  frame: Frame,
  buildDir: string,
): Frame {
  if (frame.filename === undefined) {
    return frame;
  }
  const path = frame.filename.startsWith("file://")
    ? fileURLToPath(frame.filename)
    : frame.filename;
  if (!path.startsWith(buildDir + sep)) {
    return frame;
  }
  const inBuild = relative(buildDir, path).split(sep).join("/");
  return { ...frame, filename: `${BUILD_FRAMES_PREFIX}${inBuild}` };
}

/** The share of requests that are traced, unless the deployment says otherwise. */
export const DEFAULT_TRACES_SAMPLE_RATE = 0.02;

/** The health checks, which the platform and the uptime monitors hit all day. */
const HEALTH_PATHS = new Set(["/healthz", "/publish/healthz"]);

/**
 * What share of requests to trace: what `SENTRY_TRACES_SAMPLE_RATE` says, or the
 * default where it says nothing. `0` is a choice, and turns tracing off. What is
 * not a number from 0 to 1 is a mistake in the deployment, which stops the start
 * rather than sending too much or nothing without anyone knowing.
 */
export function parseTracesSampleRate(raw: string | undefined): number {
  const text = (raw ?? "").trim();
  if (text === "") {
    return DEFAULT_TRACES_SAMPLE_RATE;
  }
  const rate = Number(text);
  if (!Number.isFinite(rate) || rate < 0 || rate > 1) {
    throw new Error(
      `SENTRY_TRACES_SAMPLE_RATE must be a number from 0 to 1, got "${text}"`,
    );
  }
  return rate;
}

/**
 * Who gets the `sentry-trace` and `baggage` headers of an outgoing request: the
 * WebAPI, which this program calls, and no one else. Left alone the SDK sends
 * them to every host, third parties included, which tells them our trace ids
 * and the release.
 */
export function tracePropagationTargets(env: NodeJS.ProcessEnv): string[] {
  const targets: string[] = [];
  const host = (env.WEBAPI_SERVER_HOST ?? "").trim();
  if (host !== "") {
    targets.push(host);
  }
  const url = (env.WEBAPI_URL ?? "").trim();
  if (url !== "") {
    targets.push(url);
  }
  return targets;
}

/**
 * Whether an incoming request is the platform or a monitor asking if the server
 * is up, which is not worth a trace.
 */
export function isHealthCheck(urlPath: string): boolean {
  return HEALTH_PATHS.has(stripQuery(urlPath));
}

/** How often the server checks in. Sentry reports it silent after about two. */
const HEARTBEAT_INTERVAL_MS = 5 * 60 * 1000;
const HEARTBEAT_MARGIN_MINUTES = 5;

/** The part of the SDK that says a server is alive. */
interface LivenessReporter {
  captureEvent(event: {
    message: string;
    level: "info";
    fingerprint: string[];
    tags: Record<string, string>;
  }): unknown;
  captureCheckIn(
    checkIn: { monitorSlug: string; status: "ok" },
    config: {
      schedule: { type: "interval"; value: number; unit: "minute" };
      checkinMargin: number;
      maxRuntime: number;
      timezone: string;
    },
  ): unknown;
}

/**
 * Proves the server is alive, as `SentryTelemetry(long_running=True)` does for
 * the Python services: sends a canary event, which must show up in the service's
 * own project, and starts checking in to its monitor. What it returns stops the
 * check-ins.
 */
export function startLiveness(
  sentry: LivenessReporter,
  options: { service: string; release: string; intervalMs?: number },
): () => void {
  const { service, release, intervalMs = HEARTBEAT_INTERVAL_MS } = options;

  // One issue per service however often it starts (the fingerprint is fixed),
  // at info level so that no alert rule treats it as a failure. The release is
  // in its message so that a deploy is checked by finding one for its release.
  // It is an event and not `captureMessage`, which adds a stack trace: Sentry then
  // titles the issue after this function, and not with the message as it does
  // those of the Python services.
  sentry.captureEvent({
    message: `canary: ${service} ${release} started`,
    level: "info",
    fingerprint: ["canary", service],
    tags: { canary: "true" },
  });

  const checkIn = () => {
    try {
      sentry.captureCheckIn(
        { monitorSlug: `heartbeat-${service}`, status: "ok" },
        {
          schedule: {
            type: "interval",
            value: Math.max(1, Math.round(intervalMs / 60_000)),
            unit: "minute",
          },
          checkinMargin: HEARTBEAT_MARGIN_MINUTES,
          maxRuntime: 1,
          timezone: "UTC",
        },
      );
    } catch (error) {
      // A failed check-in must not take the server down; if they stop, Sentry
      // reports exactly that.
      console.error("Could not check in to Sentry", error);
    }
  };

  checkIn();
  const timer = setInterval(checkIn, intervalMs);
  // The timer must not keep the process alive when the server is stopping.
  timer.unref();
  return () => clearInterval(timer);
}

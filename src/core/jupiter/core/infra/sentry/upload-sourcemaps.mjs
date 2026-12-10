// @ts-check
// Uploads the source maps of a build to Sentry, and leaves none in the build
// (ADR 0025).
//
//   node upload-sourcemaps.mjs <project> <dir>...
//
// A build that is deployed is minified, so a stack trace in an issue points at
// `index-Dk3f.js:1:48211` until Sentry has the maps. They are uploaded with the
// build, matched to it by the debug id `sentry-cli` writes into each file and its
// map, so which release they belong to cannot go wrong.
//
// The maps never ship: the build serves its `client` directory as it is, and a
// map is the whole source. They are deleted here, uploaded or not.
//
// With no `SENTRY_AUTH_TOKEN` nothing is uploaded and nothing fails: a local
// build, a preview with no token and a self-hosted image have none. With one, a
// failed upload fails the build, as a deploy that quietly has no maps is the
// same failure as an error that quietly never arrived.

import { spawnSync } from "node:child_process";
import { createRequire } from "node:module";
import { readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const CONFIG_GLOBAL = resolve(HERE, "../../../../../Config.global");
const DEFAULT_ORG = "get-thriving";

/**
 * The app's version, which is the release its events carry: `VERSION` in the
 * environment, or in `Config.global` where the server reads it from.
 *
 * @param {NodeJS.ProcessEnv} env
 * @param {string} [configGlobal]
 * @returns {string | undefined}
 */
export function readRelease(env, configGlobal = CONFIG_GLOBAL) {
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

/**
 * @typedef {object} UploadPlan
 * @property {boolean} upload
 * @property {string} reason
 * @property {string} [org]
 * @property {string} [release]
 */

/**
 * @param {NodeJS.ProcessEnv} env
 * @param {string} [configGlobal]
 * @returns {UploadPlan}
 */
export function planUpload(env, configGlobal = CONFIG_GLOBAL) {
  if ((env.SENTRY_AUTH_TOKEN ?? "").trim() === "") {
    return {
      upload: false,
      reason:
        "no SENTRY_AUTH_TOKEN; not uploading source maps, so stack traces of this build will be minified",
    };
  }
  const release = readRelease(env, configGlobal);
  if (release === undefined) {
    throw new Error(
      "SENTRY_AUTH_TOKEN is set but the version is not: set VERSION, or have VERSION in Config.global",
    );
  }
  return {
    upload: true,
    reason: `uploading source maps of release ${release}`,
    org: (env.SENTRY_ORG ?? "").trim() || DEFAULT_ORG,
    release,
  };
}

/**
 * @param {string} dir
 * @returns {string[]}
 */
export function findSourceMaps(dir) {
  /** @type {string[]} */
  const found = [];
  for (const entry of readdirSync(dir)) {
    const path = join(dir, entry);
    if (statSync(path).isDirectory()) {
      found.push(...findSourceMaps(path));
    } else if (entry.endsWith(".map")) {
      found.push(path);
    }
  }
  return found;
}

/**
 * @param {string[]} dirs
 * @returns {number} How many were deleted.
 */
export function deleteSourceMaps(dirs) {
  let count = 0;
  for (const dir of dirs) {
    for (const path of findSourceMaps(dir)) {
      rmSync(path);
      count += 1;
    }
  }
  return count;
}

/**
 * @typedef {(args: string[], env: NodeJS.ProcessEnv) => number} Run
 */

/** @type {Run} */
const runSentryCli = (args, env) => {
  // Where the package put the binary for this platform, as its own wrapper finds it.
  const { getPath } = createRequire(import.meta.url)("@sentry/cli/js/helper");
  const result = spawnSync(getPath(), args, { env, stdio: "inherit" });
  return result.status ?? 1;
};

/**
 * @param {string[]} argv `<project> <dir>...`
 * @param {NodeJS.ProcessEnv} env
 * @param {{ run?: Run, configGlobal?: string, log?: (line: string) => void }} [deps]
 * @returns {number} The exit code.
 */
export function main(argv, env, deps = {}) {
  const run = deps.run ?? runSentryCli;
  const log = deps.log ?? ((line) => console.log(`[sourcemaps] ${line}`));
  const [project, ...dirs] = argv;
  if (project === undefined || dirs.length === 0) {
    log("usage: upload-sourcemaps.mjs <project> <dir>...");
    return 2;
  }

  const plan = planUpload(env, deps.configGlobal);
  log(plan.reason);
  try {
    if (plan.upload) {
      const cliEnv = {
        ...env,
        SENTRY_ORG: plan.org,
        SENTRY_PROJECT: project,
        SENTRY_CLI_NO_TELEMETRY: "1",
      };
      for (const args of [
        ["sourcemaps", "inject", ...dirs],
        [
          "sourcemaps",
          "upload",
          "--release",
          /** @type {string} */ (plan.release),
          ...dirs,
        ],
      ]) {
        const status = run(args, cliEnv);
        if (status !== 0) {
          log(`sentry-cli ${args[0]} ${args[1]} failed with ${status}`);
          return 1;
        }
      }
    }
    return 0;
  } finally {
    const deleted = deleteSourceMaps(dirs);
    log(`removed ${deleted} source maps from the build`);
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  process.exitCode = main(process.argv.slice(2), process.env);
}

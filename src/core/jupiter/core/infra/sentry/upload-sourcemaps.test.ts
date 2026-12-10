import { mkdirSync, mkdtempSync, writeFileSync, existsSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import {
  deleteSourceMaps,
  findSourceMaps,
  main,
  planUpload,
  readRelease,
} from "#/core/infra/sentry/upload-sourcemaps.mjs";

function build(): string {
  const dir = mkdtempSync(join(tmpdir(), "sourcemaps-"));
  mkdirSync(join(dir, "assets"));
  writeFileSync(join(dir, "assets", "index-abc.js"), "console.log(1)");
  writeFileSync(join(dir, "assets", "index-abc.js.map"), "{}");
  writeFileSync(join(dir, "server.js.map"), "{}");
  return dir;
}

function configGlobal(contents: string): string {
  const dir = mkdtempSync(join(tmpdir(), "config-"));
  const path = join(dir, "Config.global");
  writeFileSync(path, contents);
  return path;
}

const NO_CONFIG = "/nonexistent/Config.global";

describe("readRelease", () => {
  it("takes the version from the environment first", () => {
    expect(
      readRelease({ VERSION: "2.0.0" }, configGlobal("VERSION=1.3.3\n")),
    ).toBe("2.0.0");
  });

  it("falls back to the version the server reads", () => {
    expect(readRelease({}, configGlobal("A=1\nVERSION=1.3.3\nB=2\n"))).toBe(
      "1.3.3",
    );
  });

  it("is undefined where there is none", () => {
    expect(readRelease({}, NO_CONFIG)).toBeUndefined();
  });
});

describe("planUpload", () => {
  it("does not upload without a token, and does not fail", () => {
    expect(planUpload({}, NO_CONFIG).upload).toBe(false);
    expect(planUpload({ SENTRY_AUTH_TOKEN: "  " }, NO_CONFIG).upload).toBe(
      false,
    );
  });

  it("uploads with a token, to our organization unless told another", () => {
    const config = configGlobal("VERSION=1.3.3\n");

    expect(planUpload({ SENTRY_AUTH_TOKEN: "t" }, config)).toMatchObject({
      upload: true,
      org: "get-thriving",
      release: "1.3.3",
    });
    expect(
      planUpload({ SENTRY_AUTH_TOKEN: "t", SENTRY_ORG: "other" }, config).org,
    ).toBe("other");
  });

  it("refuses a token with no version to name the release", () => {
    expect(() => planUpload({ SENTRY_AUTH_TOKEN: "t" }, NO_CONFIG)).toThrow(
      /VERSION/,
    );
  });
});

describe("deleteSourceMaps", () => {
  it("finds and removes the maps, at any depth, and only them", () => {
    const dir = build();

    expect(findSourceMaps(dir).sort()).toEqual([
      join(dir, "assets", "index-abc.js.map"),
      join(dir, "server.js.map"),
    ]);
    expect(deleteSourceMaps([dir])).toBe(2);
    expect(existsSync(join(dir, "assets", "index-abc.js"))).toBe(true);
    expect(findSourceMaps(dir)).toEqual([]);
  });
});

describe("main", () => {
  const log = () => {};

  it("with no token runs nothing, succeeds, and ships no maps", () => {
    const dir = build();
    const calls: string[][] = [];

    const code = main(
      ["webui", dir],
      {},
      {
        run: (args) => (calls.push(args), 0),
        configGlobal: NO_CONFIG,
        log,
      },
    );

    expect(code).toBe(0);
    expect(calls).toEqual([]);
    expect(findSourceMaps(dir)).toEqual([]);
  });

  it("with a token injects the debug ids, then uploads for the release", () => {
    const dir = build();
    const calls: { args: string[]; project?: string; org?: string }[] = [];

    const code = main(
      ["webui", dir],
      { SENTRY_AUTH_TOKEN: "t" },
      {
        run: (args, env) => {
          calls.push({
            args,
            project: env.SENTRY_PROJECT,
            org: env.SENTRY_ORG,
          });
          return 0;
        },
        configGlobal: configGlobal("VERSION=1.3.3\n"),
        log,
      },
    );

    expect(code).toBe(0);
    expect(calls).toEqual([
      {
        args: ["sourcemaps", "inject", dir],
        project: "webui",
        org: "get-thriving",
      },
      {
        args: ["sourcemaps", "upload", "--release", "1.3.3", dir],
        project: "webui",
        org: "get-thriving",
      },
    ]);
    expect(findSourceMaps(dir)).toEqual([]);
  });

  it("fails the build when the upload fails, and still removes the maps", () => {
    const dir = build();

    const code = main(
      ["webui", dir],
      { SENTRY_AUTH_TOKEN: "t" },
      {
        run: (args) => (args[1] === "upload" ? 1 : 0),
        configGlobal: configGlobal("VERSION=1.3.3\n"),
        log,
      },
    );

    expect(code).toBe(1);
    expect(findSourceMaps(dir)).toEqual([]);
  });

  it("wants a project and a directory", () => {
    expect(main(["webui"], {}, { log })).toBe(2);
  });
});

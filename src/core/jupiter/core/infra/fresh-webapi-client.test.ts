import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { freshWebapiClient } from "#/core/infra/fresh-webapi-client";

let dir: string;

beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), "webapi-client-"));
  mkdirSync(join(dir, "models"));
  writeFileSync(join(dir, "index.js"), "exports.A = 1;");
  writeFileSync(join(dir, "models", "A.js"), "exports.A = 1;");
});

afterEach(() => {
  rmSync(dir, { recursive: true });
});

describe("freshWebapiClient", () => {
  it("keeps its name while the client is the same", () => {
    const before = freshWebapiClient(dir).name;
    writeFileSync(join(dir, "index.js"), "exports.A = 1;");
    writeFileSync(join(dir, "index.d.ts"), "export declare const A = 1;");

    expect(freshWebapiClient(dir).name).toBe(before);
  });

  it("changes it when any of the client changes", () => {
    const before = freshWebapiClient(dir).name;
    writeFileSync(join(dir, "models", "A.js"), "exports.A = 2;");
    const changed = freshWebapiClient(dir).name;
    writeFileSync(join(dir, "models", "B.js"), "exports.B = 1;");

    expect(changed).not.toBe(before);
    expect(freshWebapiClient(dir).name).not.toBe(changed);
  });

  it("is only for the dev server, and can do without a client", () => {
    const plugin = freshWebapiClient(join(dir, "missing"));

    expect(plugin).toEqual({
      name: "fresh-webapi-client:not-compiled",
      apply: "serve",
    });
  });
});

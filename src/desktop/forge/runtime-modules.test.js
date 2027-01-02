import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { copyRuntimeModules } from "./runtime-modules.js";

describe("the packages put into the packaged app", () => {
  let root;
  let app;
  let out;

  function addPackage(dir, dependencies = {}, files = { "index.js": "" }) {
    const full = path.join(root, dir);
    fs.mkdirSync(full, { recursive: true });
    fs.writeFileSync(
      path.join(full, "package.json"),
      JSON.stringify({ dependencies }),
    );
    for (const [name, content] of Object.entries(files)) {
      fs.mkdirSync(path.dirname(path.join(full, name)), { recursive: true });
      fs.writeFileSync(path.join(full, name), content);
    }
  }

  const has = (name) => fs.existsSync(path.join(out, "node_modules", name));

  beforeEach(() => {
    root = fs.realpathSync(
      fs.mkdtempSync(path.join(os.tmpdir(), "runtime-modules-")),
    );
    app = path.join(root, "src/app");
    out = path.join(root, "out");
  });

  afterEach(() => {
    fs.rmSync(root, { recursive: true, force: true });
  });

  it("takes them, and what they need, from the workspace", () => {
    addPackage("src/app", { direct: "^1.0.0", "@scope/other": "^1.0.0" });
    addPackage("node_modules/direct", { shared: "^1.0.0" });
    addPackage("node_modules/@scope/other", { shared: "^1.0.0" });
    addPackage("node_modules/shared", { direct: "^1.0.0" });
    addPackage("node_modules/unrelated");

    copyRuntimeModules(app, out);

    expect(has("direct/index.js")).toBe(true);
    expect(has("@scope/other/index.js")).toBe(true);
    expect(has("shared/index.js")).toBe(true);
    expect(has("unrelated")).toBe(false);
  });

  it("leaves a package's own node_modules in it, and takes what those need", () => {
    addPackage("src/app", { direct: "^1.0.0" });
    addPackage("node_modules/direct", { nested: "^2.0.0", again: "^1.0.0" });
    addPackage("node_modules/direct/node_modules/nested", {
      outside: "^1.0.0",
    });
    addPackage("node_modules/direct/node_modules/again", { nested: "^2.0.0" });
    addPackage("node_modules/outside");

    copyRuntimeModules(app, out);

    expect(has("direct/node_modules/nested/index.js")).toBe(true);
    expect(has("nested")).toBe(false);
    expect(has("outside/index.js")).toBe(true);
  });

  it("takes only the code of our own packages, through their link", () => {
    addPackage("src/app", { "@ours/shell": "workspace:*" });
    addPackage("src/shell", { bundler: "^1.0.0" }, { "lib/index.js": "" });
    addPackage("src/shell/node_modules/bundler");
    fs.mkdirSync(path.join(app, "node_modules/@ours"), { recursive: true });
    fs.symlinkSync(
      path.join(root, "src/shell"),
      path.join(app, "node_modules/@ours/shell"),
    );

    copyRuntimeModules(app, out);

    expect(has("@ours/shell/lib/index.js")).toBe(true);
    expect(
      fs.lstatSync(path.join(out, "node_modules/@ours/shell")).isDirectory(),
    ).toBe(true);
    expect(has("@ours/shell/node_modules")).toBe(false);
    expect(has("bundler")).toBe(false);
  });

  it("needs nothing of an app with no dependencies", () => {
    addPackage("src/app");
    fs.writeFileSync(path.join(app, "package.json"), "{}");

    copyRuntimeModules(app, out);

    expect(fs.existsSync(out)).toBe(false);
  });

  it("stops at a package that is not installed", () => {
    addPackage("src/app", { "not-there-at-all": "^1.0.0" });

    expect(() => copyRuntimeModules(app, out)).toThrow(
      /not-there-at-all, which .* needs, is not installed/,
    );
  });

  it("stops at two versions of a package, as it has one place for it", () => {
    addPackage("src/app", { shared: "^1.0.0", direct: "^1.0.0" });
    addPackage("src/app/node_modules/shared");
    addPackage("node_modules/direct", { shared: "^2.0.0" });
    addPackage("node_modules/shared");

    expect(() => copyRuntimeModules(app, out)).toThrow(
      "The app needs two versions of shared",
    );
  });
});

// The packages the main process imports while it runs, put into the packaged app.
//
// Most are hoisted to the node_modules of the workspace, which is outside the
// folder Electron packages. Left to itself, the app is built without them, and
// stops with "Cannot find package" as soon as it is opened.

import fs from "node:fs";
import path from "node:path";

function readPackage(dir) {
  return JSON.parse(fs.readFileSync(path.join(dir, "package.json"), "utf8"));
}

/** Where Node finds a package imported from `fromDir`. */
function findPackage(name, fromDir) {
  for (let dir = fromDir; ; dir = path.dirname(dir)) {
    const candidate = path.join(dir, "node_modules", name);
    if (fs.existsSync(path.join(candidate, "package.json"))) {
      return fs.realpathSync(candidate);
    }
    if (dir === path.dirname(dir)) {
      throw new Error(`${name}, which ${fromDir} needs, is not installed`);
    }
  }
}

function isWithin(dir, parent) {
  return dir.startsWith(parent + path.sep);
}

/**
 * Copies what `appDir` depends on, and what that depends on, into the
 * node_modules of the packaged app.
 *
 * @param {string} appDir The source of the app, with its package.json.
 * @param {string} outDir The app being packaged.
 */
export function copyRuntimeModules(appDir, outDir) {
  const copied = new Map();

  function copyDependencies(dir, parent) {
    const dependencies = readPackage(dir).dependencies ?? {};
    for (const [name, version] of Object.entries(dependencies)) {
      copyPackage(name, version, dir, parent);
    }
  }

  function copyPackage(name, version, fromDir, parent) {
    const source = findPackage(name, fromDir);
    // A package's own node_modules are copied with it, and only what they need
    // from outside is left to look at.
    if (parent && isWithin(source, parent)) {
      if (!copied.has(source)) {
        copied.set(source, name);
        copyDependencies(source, parent);
      }
      return;
    }

    const target = path.join(outDir, "node_modules", name);
    if (copied.has(source)) {
      return;
    }
    if (fs.existsSync(target)) {
      throw new Error(`The app needs two versions of ${name}`);
    }
    copied.set(source, name);

    // Of our own packages only the code is used. What they depend on is there
    // for building the app's pages.
    const isOurs = version.startsWith("workspace:");
    fs.cpSync(source, target, {
      recursive: true,
      dereference: true,
      filter: (file) =>
        !isOurs || !path.relative(source, file).startsWith("node_modules"),
    });
    if (!isOurs) {
      copyDependencies(source, source);
    }
  }

  copyDependencies(appDir, null);
}

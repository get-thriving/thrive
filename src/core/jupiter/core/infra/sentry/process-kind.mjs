// @ts-check
// Which process `node --import` has loaded the instrumentation into.

/**
 * Whether this is the package manager's own process, the `npx` that starts the
 * server, as opposed to the server it starts. `NODE_OPTIONS` reaches both, and
 * only the server should report: the other would send a second canary and keep
 * checking in for as long as the server runs, which would hide it dying.
 *
 * @param {string | undefined} script `process.argv[1]`, the script node runs.
 */
export function isPackageManagerProcess(script) {
  return /[\\/]npm[\\/](bin|lib)[\\/]|[\\/](npx|npm|pnpm|yarn)(-cli)?(\.c?js)?$/.test(
    script ?? "",
  );
}

// Pages of the web UI that other code links to, in one place.

/** Where someone makes an account, on a hosted or local instance. */
export const CREATE_USER_PATH = "/app/lifecycle/init/local/create-user";
/** Where the first user of a self-hosted instance makes theirs. */
export const CREATE_FIRST_USER_PATH =
  "/app/lifecycle/init/local/create-first-user";
export const LOGIN_PATH = "/app/lifecycle/login/local/login";

/**
 * Where a self-hosted instance's license is bought: the store of the hosted
 * Thrive (ADR 0024). It needs no sign in, so it is under `public`. Its pages
 * are `/success`, `/license` and `/manage` below it.
 */
export const SELF_HOSTED_STORE_PATH = "/app/public/store/self-hosted";
/** Sends a buyer on to Stripe's page for managing the subscription. */
export const SELF_HOSTED_STORE_MANAGE_PATH = `${SELF_HOSTED_STORE_PATH}/manage`;

/** An external calendar export, which is shared with no sign in. The external id follows. */
export const PUBLIC_SCHEDULE_EXPORT_PATH = "/app/public/schedule/export";

export const WORKSPACE_ROUTE_MATCHER = /\/app\/workspace\/(.*)/;

/** Authenticated workspace shell, including `/app/workspace` itself. */
export function isWorkspacePath(pathname: string): boolean {
  return (
    pathname === "/app/workspace" || pathname.startsWith("/app/workspace/")
  );
}
const TRUNK_ROUTE_MATCHER = /\/app\/workspace\/([^/]*)(\/.*)?/;

export function extractTrunkFromPath(path: string): string {
  const match = path.match(TRUNK_ROUTE_MATCHER);
  if (match !== null) {
    return `/app/workspace/${match[1]}`;
  }

  if (path === "/app/workspace") {
    return path;
  }

  return null as unknown as string;
  // throw new Error(`Could not extract trunk from path: ${path}`);
}

const STRICT_TRUNK_ROUTE_MATCHER = /\/app\/workspace\/([^/]*)/;
const BRANCH_ROUTE_MATCHER = /\/app\/workspace\/([^/]*)\/([^/]*)(\/.*)?/;

export function extractBranchFromPath(path: string): string {
  const match = path.match(BRANCH_ROUTE_MATCHER);
  if (match !== null) {
    return `/app/workspace/${match[1]}/${match[2]}`;
  }

  const strictMatch = path.match(STRICT_TRUNK_ROUTE_MATCHER);
  if (strictMatch !== null) {
    return `/app/workspace/${strictMatch[1]}`;
  }

  return null as unknown as string;
  // throw new Error(`Could not extract branch from path: ${path}`);
}

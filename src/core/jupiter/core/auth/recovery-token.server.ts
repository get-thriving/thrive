import { createCookie } from "react-router";

import { RECOVERY_TOKEN_COOKIE_NAME } from "#/core/infra/names";

/** The one page that shows a recovery token, and the only one its cookie goes to. */
export const SHOW_RECOVERY_TOKEN_PATH =
  "/app/lifecycle/util/local/show-recovery-token";

// A recovery token resets the password, so it travels from the action that
// made it to the page that shows it in a cookie, not in the address: an
// address stays in the browser's history and in the logs and traces of
// everything the request goes through. The cookie is out of reach of scripts,
// goes only to that page, and is gone soon after, so a reload still shows the
// token while it is being copied. The security setting is service-level
// configuration, so callers pass it in.
function recoveryTokenCookie(secure: boolean) {
  return createCookie(RECOVERY_TOKEN_COOKIE_NAME, {
    httpOnly: true,
    maxAge: 60 * 15,
    path: SHOW_RECOVERY_TOKEN_PATH,
    sameSite: "strict",
    secure: secure,
  });
}

/**
 * The `Set-Cookie` that hands a new recovery token to the page that shows it.
 *
 * Go there with `redirectDocument`. A plain `redirect` moves inside the app,
 * which asks for the data of the page at another address (the page's own with
 * `.data` after it), and the cookie does not go there.
 */
export async function saveRecoveryToken(token: string, secure: boolean) {
  return await recoveryTokenCookie(secure).serialize(token);
}

/** The recovery token handed to the page, or `null` when there is none. */
export async function loadRecoveryToken(
  cookieHeader: string | null,
): Promise<string | null> {
  const token = await recoveryTokenCookie(false).parse(cookieHeader);
  return typeof token === "string" && token !== "" ? token : null;
}

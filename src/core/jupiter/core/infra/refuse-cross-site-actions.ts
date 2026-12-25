import type { MiddlewareFunction } from "react-router";
import { ReasonPhrases, StatusCodes } from "http-status-codes";

/**
 * Where another site may post to us: Apple sends its sign-in back with a form
 * post from its own site (`response_mode=form_post`). That route checks the
 * state our WebAPI signed instead (ADR 0028).
 */
const CROSS_SITE_POSTS_ALLOWED = new Set(["/app/lifecycle/init/apple/ready"]);

function isSafeMethod(method: string): boolean {
  return method === "GET" || method === "HEAD" || method === "OPTIONS";
}

/**
 * Whether the browser says the request comes from another site's page.
 *
 * As React Router does for the actions of pages: the `Origin` the browser sent
 * must be the origin of the request (behind a proxy, `trust-proxy.cjs` makes
 * them agree). `Sec-Fetch-Site`, where the browser sends it, says the same and
 * also covers a request with no `Origin`. A request with neither, which no
 * browser sends for a form post, is not a browser's.
 */
export function isCrossSiteRequest(request: Request): boolean {
  const fetchSite = request.headers.get("Sec-Fetch-Site");
  if (fetchSite === "cross-site" || fetchSite === "same-site") {
    return true;
  }

  const origin = request.headers.get("Origin");
  if (origin === null) {
    return false;
  }
  try {
    return new URL(origin).origin !== new URL(request.url).origin;
  } catch {
    // "null", which a browser sends for a page with no origin of its own.
    return true;
  }
}

/**
 * Route middleware for the root route: no other site's page may post to us.
 *
 * React Router refuses such posts to the actions of pages, but not to those of
 * resource routes, which have no page. Most of them need the session cookie,
 * which the browser keeps off posts from other sites (it is SameSite=Lax), but
 * some do not: signing out, and signing in with a code from the app's own
 * Google or Apple sign-in. Another site could sign a person out, or sign them
 * in to an account of its choosing and read what they then put in it. This is
 * here once so that no route has to remember it.
 */
export const refuseCrossSiteActions: MiddlewareFunction<Response> = async (
  { request },
  next,
) => {
  if (
    !isSafeMethod(request.method) &&
    !CROSS_SITE_POSTS_ALLOWED.has(new URL(request.url).pathname) &&
    isCrossSiteRequest(request)
  ) {
    throw new Response(ReasonPhrases.FORBIDDEN, {
      status: StatusCodes.FORBIDDEN,
    });
  }
  return next();
};

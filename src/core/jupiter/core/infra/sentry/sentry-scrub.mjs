// @ts-check
// What leaves the process in a Sentry event (ADR 0025).
//
// Thrive holds journals, plans and contacts, so an event never carries a request
// body, a cookie, a query string or a credential header, and the breadcrumbs
// leave out what the console printed. The user it names is an opaque id and
// nothing else, never an email, a name or an address. This is plain JavaScript,
// not TypeScript,
// because the Node `--import` file runs before anything is built and shares it
// with the browser code.

/** Headers that carry a credential or the page the user was on. */
const SENSITIVE_HEADERS = new Set([
  "authorization",
  "proxy-authorization",
  "cookie",
  "set-cookie",
  "x-api-key",
  "referer",
]);

/**
 * A URL without its query string or fragment, which can carry tokens, OAuth
 * codes and the text of a search.
 *
 * @param {string} url
 * @returns {string}
 */
export function stripQuery(url) {
  return url.split(/[?#]/, 1)[0];
}

/**
 * @param {import("@sentry/react-router").ErrorEvent} event
 * @returns {import("@sentry/react-router").ErrorEvent}
 */
export function scrubEvent(event) {
  const request = event.request;
  if (request !== undefined) {
    delete request.data;
    delete request.cookies;
    delete request.query_string;
    if (typeof request.url === "string") {
      request.url = stripQuery(request.url);
    }
    if (request.headers !== undefined) {
      request.headers = Object.fromEntries(
        Object.entries(request.headers).filter(
          ([name]) => !SENSITIVE_HEADERS.has(name.toLowerCase()),
        ),
      );
    }
  }
  // However it got there, the user is the id and nothing else.
  const userId = event.user?.id;
  if (userId === undefined || userId === null || userId === "") {
    delete event.user;
  } else {
    event.user = { id: String(userId) };
  }
  return event;
}

/**
 * A URL, or an absolute path, followed by its query string or fragment. What it
 * keeps is the part before them.
 */
const URL_WITH_QUERY =
  /(\bhttps?:\/\/[^\s"'?#]+|(?<=^|[\s"'(])\/[^\s"'?#]*)[?#][^\s"')]*/g;

/**
 * What the server printed, as it is sent to Sentry Logs.
 *
 * A message is free text, which cannot be cleaned, so what keeps it clean is
 * what is let in: only the server's own warnings and errors (see
 * `instrument.server.mjs`). What is done here is to take the query strings out of
 * the URLs in it, as from those of an event, and to drop the arguments the
 * message was built from, which are in it already.
 *
 * @param {import("@sentry/react-router").Log} log
 * @returns {import("@sentry/react-router").Log}
 */
export function scrubLog(log) {
  if (typeof log.message === "string") {
    log.message = log.message.replace(URL_WITH_QUERY, "$1");
  }
  if (log.attributes !== undefined) {
    for (const name of Object.keys(log.attributes)) {
      if (name.startsWith("sentry.message.parameter")) {
        delete log.attributes[name];
      }
    }
  }
  return log;
}

/**
 * @param {import("@sentry/react-router").Breadcrumb} breadcrumb
 * @returns {import("@sentry/react-router").Breadcrumb | null}
 */
export function scrubBreadcrumb(breadcrumb) {
  if (breadcrumb.category === "console") {
    // Whatever the app printed, which can be anything the user typed.
    return null;
  }
  const data = breadcrumb.data;
  if (data !== undefined) {
    for (const key of ["url", "from", "to"]) {
      if (typeof data[key] === "string") {
        data[key] = stripQuery(data[key]);
      }
    }
  }
  return breadcrumb;
}

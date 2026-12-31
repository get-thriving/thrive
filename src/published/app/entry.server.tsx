import { PassThrough } from "stream";

import { createReadableStreamFromReadable } from "@react-router/node";
import type { EntryContext, HandleErrorFunction } from "react-router";
import * as Sentry from "@sentry/react-router";
import { ServerRouter } from "react-router";
import { renderToPipeableStream } from "react-dom/server";
import { PUBLISHED_ROUTE_PREFIX } from "@jupiter/core/common/sub/publish/published-share-url";
import { GLOBAL_PROPERTIES } from "@jupiter/core/config-server";
import {
  ENV_HEADER,
  HOSTING_HEADER,
  INSTANCE_HEADER,
  UNIVERSE_HEADER,
  VERSION_HEADER,
} from "@jupiter/core/infra/names";
import {
  describeExpectedRouteError,
  isExpectedRouteError,
} from "@jupiter/core/infra/telemetry/sentry/sentry-route-errors";
import { registerApiClients } from "@jupiter/core/infra/api-clients.server";

import { SERVICE_PROPERTIES } from "~/logic/config.server";

// Single fetch aborts a data stream after this long (it defaults to 4950ms).
// The document render gets a little longer, so React's own abort doesn't fire
// first and cut a stream that is still within its budget.

// Tell core how this service builds an API client: every visitor is a guest,
// and the frontdoor cookie is never set on this domain.
registerApiClients({
  webApiServerUrl: SERVICE_PROPERTIES.webApiServerUrl,
  readsFrontDoorCookie: false,
});

export const streamTimeout = 5000;

// What a loader, an action or a render throws goes to Sentry, and still to the
// log, which stays the first place to look (ADR 0026).
const reportToSentry = Sentry.createSentryHandleError({ logErrors: true });
export const handleError: HandleErrorFunction = (error, args) => {
  if (isExpectedRouteError(error)) {
    // Not an issue, but it is in the log, at the level of one (ADR 0026).
    if (!args.request.signal.aborted) {
      console.warn(describeExpectedRouteError(error, args.request));
    }
    return;
  }

  reportToSentry(error, args);
};

const ABORT_DELAY = streamTimeout + 1000;

export default function handleRequest(
  request: Request,
  responseStatusCode: number,
  responseHeaders: Headers,
  routerContext: EntryContext,
) {
  // Bots, probes and people who open the bare domain ask for `/` and the like,
  // which no route can match. The router renders nothing at all outside its
  // basename, and warns about it, so don't get it involved.
  if (!isUnderBasename(new URL(request.url).pathname)) {
    return new Response("Not Found", {
      status: responseStatusCode,
      headers: { "Content-Type": "text/plain; charset=utf-8" },
    });
  }

  return new Promise((resolve, reject) => {
    let didError = false;
    let done = false;

    const { pipe, abort } = renderToPipeableStream(
      <ServerRouter context={routerContext} url={request.url} />,
      {
        onShellReady() {
          const body = new PassThrough();

          // Say the encoding outright. Left to guess, the browser can read the
          // UTF-8 bytes as Latin-1 - "·" arrives as "Â·" - and every page with
          // a character outside ASCII then fails to hydrate.
          responseHeaders.set("Content-Type", "text/html; charset=utf-8");
          responseHeaders.set(UNIVERSE_HEADER, GLOBAL_PROPERTIES.universe);
          responseHeaders.set(ENV_HEADER, GLOBAL_PROPERTIES.env);
          responseHeaders.set(INSTANCE_HEADER, GLOBAL_PROPERTIES.instance);
          responseHeaders.set(HOSTING_HEADER, GLOBAL_PROPERTIES.hosting);
          responseHeaders.set(VERSION_HEADER, GLOBAL_PROPERTIES.version);
          responseHeaders.set("X-Frame-Options", "DENY");

          done = true;

          resolve(
            new Response(
              // Not Node's own `Readable.toWeb`: when the client goes away with
              // data still queued, it writes to the closed stream from an event
              // handler, which nothing can catch and which ends the process.
              createReadableStreamFromReadable(body),
              {
                headers: responseHeaders,
                status: didError ? 500 : responseStatusCode,
              },
            ),
          );

          pipe(body);
        },
        onShellError(error: unknown) {
          done = true;
          reject(error);
        },
        onError(error: unknown) {
          didError = true;
          console.error(error);
          Sentry.captureException(error);
        },
      },
    );

    setTimeout(() => {
      if (!done) {
        abort();
      }
    }, ABORT_DELAY);
  });
}

/** Whether the router would take this path, which ignores case as it does. */
function isUnderBasename(pathname: string): boolean {
  return `${pathname.toLowerCase()}/`.startsWith(`${PUBLISHED_ROUTE_PREFIX}/`);
}

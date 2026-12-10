// @ts-check
// How the Node server and the browser trace, which is rarely (ADR 0025).
//
// Tracing is for the question errors cannot answer: where the time of a slow
// request went, across the browser, the WebUI server and the WebAPI. It is not
// for counting, so a small share of requests is enough, and the quota stays
// small. This is plain JavaScript, like the other files here, because the Node
// `--import` file runs before anything is built and shares it with the browser.

import { stripQuery } from "./sentry-scrub.mjs";

/** The share of requests that are traced, unless the deployment says otherwise. */
export const DEFAULT_TRACES_SAMPLE_RATE = 0.02;

/** The health checks, which the platform and the uptime monitors hit all day. */
const HEALTH_PATHS = new Set(["/healthz", "/publish/healthz"]);

/**
 * The attributes of a span that hold a URL, which can carry a token, an OAuth
 * code or what someone searched for.
 */
const URL_ATTRIBUTES = ["url.full", "http.url", "http.target", "url.path"];

/** The attributes that are a query string or a fragment and nothing else. */
const QUERY_ATTRIBUTES = [
  "url.query",
  "http.query",
  "url.fragment",
  "http.fragment",
  "http.request.query",
];

/**
 * What share of requests to trace: what `SENTRY_TRACES_SAMPLE_RATE` says, or the
 * default where it says nothing. `0` is a choice, and turns tracing off. What is
 * not a number from 0 to 1 is a mistake in the deployment, which stops the start
 * rather than sending too much or nothing without anyone knowing.
 *
 * @param {string | undefined} raw
 * @returns {number}
 */
export function parseTracesSampleRate(raw) {
  const text = (raw ?? "").trim();
  if (text === "") {
    return DEFAULT_TRACES_SAMPLE_RATE;
  }
  const rate = Number(text);
  if (!Number.isFinite(rate) || rate < 0 || rate > 1) {
    throw new Error(
      `SENTRY_TRACES_SAMPLE_RATE must be a number from 0 to 1, got "${text}"`,
    );
  }
  return rate;
}

/**
 * Who gets the `sentry-trace` and `baggage` headers of an outgoing request: the
 * WebAPI, which this program calls, and no one else. Left alone the SDK sends
 * them to every host, third parties included, which tells them our trace ids
 * and the release.
 *
 * @param {Record<string, string | undefined>} env
 * @returns {string[]}
 */
export function tracePropagationTargets(env) {
  const targets = [];
  const host = (env.WEBAPI_SERVER_HOST ?? "").trim();
  if (host !== "") {
    targets.push(host);
  }
  const url = (env.WEBAPI_URL ?? "").trim();
  if (url !== "") {
    targets.push(url);
  }
  return targets;
}

/**
 * Whether an incoming request is the platform or a monitor asking if the server
 * is up, which is not worth a trace.
 *
 * @param {string} urlPath
 * @returns {boolean}
 */
export function isHealthCheck(urlPath) {
  return HEALTH_PATHS.has(stripQuery(urlPath));
}

/**
 * A span as it is sent, without the query strings and fragments of the URLs in
 * it, and without the attributes that are nothing else. Works on the span as the
 * Node server and the browser both stream it, which is a name and attributes.
 *
 * @template {{ name: string, attributes?: Record<string, unknown> }} Span
 * @param {Span} span
 * @returns {Span}
 */
export function scrubSpan(span) {
  // A name is a method and a URL: "GET http://webapi:8000/x?y=1".
  span.name = span.name.replace(/(\S+)[?#]\S*/g, "$1");
  const attributes = span.attributes;
  if (attributes === undefined) {
    return span;
  }
  for (const name of QUERY_ATTRIBUTES) {
    delete attributes[name];
  }
  for (const name of URL_ATTRIBUTES) {
    const value = attributes[name];
    if (typeof value === "string") {
      attributes[name] = stripQuery(value);
    } else if (
      typeof value === "object" &&
      value !== null &&
      "value" in value &&
      typeof value.value === "string"
    ) {
      value.value = stripQuery(value.value);
    }
  }
  return span;
}

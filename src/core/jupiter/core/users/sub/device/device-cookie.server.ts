import { randomUUID } from "node:crypto";

import { createCookie } from "react-router";
import { z } from "zod";

import type { FrontDoorInfo } from "#/core/frontdoor";
import { DEVICE_COOKIE_NAME } from "#/core/infra/names";

const DEVICE_COOKIE_SCHEMA = z.object({
  // The random id of a browser, which has none of its own. An app that sends its
  // id through the front door goes by that one instead, and what is here is the
  // id it had before its build did so, if any.
  id: z.string().optional(),
  // What was last registered, to tell when there is something new to say.
  registered: z.string().optional(),
  // The mark of the push address the WebAPI was last told of (ADR 0032), to tell
  // when the browser moved to another, or another user signed in.
  pushed: z.string().optional(),
});

/** What we remember about a device, on the device (ADR 0031). */
export type DeviceCookie = z.infer<typeof DEVICE_COOKIE_SCHEMA>;

// Host-only, with no Domain attribute, like the rest of our cookies.
function deviceCookie(secure: boolean) {
  return createCookie(DEVICE_COOKIE_NAME, {
    httpOnly: true,
    // A year from the last visit, as it is saved again at least once a day.
    maxAge: 60 * 60 * 24 * 365,
    path: "/",
    sameSite: "lax",
    secure: secure,
  });
}

export async function saveDeviceCookie(
  device: DeviceCookie,
  secure: boolean,
): Promise<string> {
  return await deviceCookie(secure).serialize(device);
}

export async function loadDeviceCookie(
  request: Request,
): Promise<DeviceCookie> {
  const raw = await deviceCookie(false).parse(request.headers.get("Cookie"));
  const parsed = DEVICE_COOKIE_SCHEMA.safeParse(raw);
  return parsed.success ? parsed.data : {};
}

/** The id the device goes by, or undefined if it has not been given one yet. */
export function deviceIdFor(
  frontDoor: FrontDoorInfo,
  cookie: DeviceCookie,
): string | undefined {
  return frontDoor.deviceId ?? cookie.id;
}

/**
 * Gives an id to a device that has none, as a cookie to set, or null when it has
 * one.
 *
 * This and registering are apart on purpose: the id counts only once the browser
 * sends it back. Several tabs opened together, on a browser we don't know, get an
 * id each and keep only the last one, so they end up as one device and not many.
 */
export async function ensureDeviceCookie(
  request: Request,
  frontDoor: FrontDoorInfo,
  secure: boolean,
): Promise<string | null> {
  const cookie = await loadDeviceCookie(request);
  if (deviceIdFor(frontDoor, cookie) !== undefined) {
    return null;
  }
  return await saveDeviceCookie({ ...cookie, id: randomUUID() }, secure);
}

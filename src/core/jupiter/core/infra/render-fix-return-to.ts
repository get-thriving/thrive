import { Buffer } from "buffer-polyfill";

// Where to send someone back to after the render fix page travels in a query
// parameter, so it is base64url encoded. Plain base64 doesn't survive a query
// string: "+" arrives as a space, and the "=" padding gets percent-encoded on
// one side of a render but not the other, which is its own hydration mismatch.

export function encodeRenderFixReturnTo(url: string): string {
  return Buffer.from(url, "utf-8")
    .toString("base64")
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");
}

// Somewhere on this site, should what comes in not be.
const FALLBACK_RETURN_TO = "/";

/**
 * The path to send someone back to. The query can be written by anyone, so
 * only a path on this site is kept: the "Return" button is not a way to send
 * someone from our page to another.
 */
export function decodeRenderFixReturnTo(value: string): string {
  const decoded = Buffer.from(
    value.replace(/-/g, "+").replace(/_/g, "/"),
    "base64",
  ).toString("utf-8");
  return isPathOnThisSite(decoded) ? decoded : FALLBACK_RETURN_TO;
}

function isPathOnThisSite(path: string): boolean {
  if (!path.startsWith("/") || path.startsWith("//") || path.includes("\\")) {
    return false;
  }
  const base = "http://this.site";
  try {
    return new URL(path, base).origin === base;
  } catch {
    return false;
  }
}

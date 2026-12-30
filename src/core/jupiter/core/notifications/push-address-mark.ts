/**
 * What a browser keeps to tell whether the WebAPI knows its push address, for
 * the user who is signed in now (ADR 0032). The address itself is a secret, so
 * what is kept is only good for comparing.
 */
export async function pushAddressMark(
  userRefId: string,
  pushAddress: string,
): Promise<string> {
  const digest = await crypto.subtle.digest(
    "SHA-256",
    new TextEncoder().encode(`${userRefId}:${pushAddress}`),
  );
  return Array.from(new Uint8Array(digest), (byte) =>
    byte.toString(16).padStart(2, "0"),
  ).join("");
}

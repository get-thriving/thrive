/**
 * What a browser keeps to tell whether the WebAPI knows its push address, for
 * the user who is signed in now (ADR 0032). The address itself is a secret, so
 * what is kept is only good for comparing.
 *
 * It is a 64 bit FNV-1a, far too short to get the long random address back from.
 * `crypto.subtle` is not there on a page that is not secure, which is what the
 * Android emulator gets from an instance on the developer's machine.
 */
export function pushAddressMark(
  userRefId: string,
  pushAddress: string,
): string {
  let hash = 0xcbf29ce484222325n;
  for (const byte of new TextEncoder().encode(`${userRefId}:${pushAddress}`)) {
    hash = BigInt.asUintN(64, (hash ^ BigInt(byte)) * 0x100000001b3n);
  }
  return hash.toString(16).padStart(16, "0");
}

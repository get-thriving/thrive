// The id an app gives a server for the device it runs on (ADR 0031).

/**
 * What a server gets to know the device by: the SHA-256 of the device's own id
 * and the server's origin. The same phone is another device to each server, so
 * two of them can't tell that they serve the same one, and the id itself never
 * leaves the app.
 *
 * Gives null when there is no id to be had. The server then gives the device one
 * itself, so nothing here may keep the app from opening.
 */
export async function deviceIdForServer(ownDeviceId, serverUrl) {
  if (!ownDeviceId) {
    return null;
  }

  try {
    const digest = await globalThis.crypto.subtle.digest(
      "SHA-256",
      new TextEncoder().encode(`${new URL(serverUrl).origin}|${ownDeviceId}`),
    );
    return Array.from(new Uint8Array(digest), (byte) =>
      byte.toString(16).padStart(2, "0"),
    ).join("");
  } catch (err) {
    console.error(`Could not make a device id: ${err.message}`);
    return null;
  }
}

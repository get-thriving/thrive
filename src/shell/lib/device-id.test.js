import { afterEach, describe, expect, it, vi } from "vitest";

import { deviceIdForServer } from "./device-id.js";

const OURS = "https://app.example.org";
const THEIRS = "https://thrive.example.net";

describe("the id of the device for a server", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("is always the same for a server, whatever its address leads to", async () => {
    const id = await deviceIdForServer("phone-1", OURS);

    expect(id).toMatch(/^[0-9a-f]{64}$/u);
    expect(await deviceIdForServer("phone-1", `${OURS}/`)).toBe(id);
    expect(await deviceIdForServer("phone-1", `${OURS}/app?x=1`)).toBe(id);
  });

  it("is another one for another server, and for another device", async () => {
    const id = await deviceIdForServer("phone-1", OURS);

    expect(await deviceIdForServer("phone-1", THEIRS)).not.toBe(id);
    expect(await deviceIdForServer("phone-2", OURS)).not.toBe(id);
  });

  it("is none for a device that has none", async () => {
    expect(await deviceIdForServer(undefined, OURS)).toBeNull();
    expect(await deviceIdForServer("", OURS)).toBeNull();
  });

  it("is none where it cannot be hashed, rather than an error", async () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    vi.stubGlobal("crypto", {});

    expect(await deviceIdForServer("phone-1", OURS)).toBeNull();
  });
});

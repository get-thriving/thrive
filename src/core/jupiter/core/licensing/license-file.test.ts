import { describe, expect, it } from "vitest";

import { MAX_LICENSE_FILE_BYTES } from "#/core/licensing/license-file";

describe("MAX_LICENSE_FILE_BYTES", () => {
  it("is far more than a license, and far less than a stray file", () => {
    expect(MAX_LICENSE_FILE_BYTES).toBe(16 * 1024);
  });
});

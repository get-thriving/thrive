import { afterEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({ findSigningProblems: vi.fn() }));

vi.mock("dotenv", () => ({ config: vi.fn() }));
vi.mock("./signing.js", () => ({
  findSigningProblems: mocks.findSigningProblems,
}));

describe("the check before a build of the Mac apps", () => {
  const before = process.exitCode;

  afterEach(() => {
    process.exitCode = before;
  });

  async function check(problems) {
    vi.resetModules();
    mocks.findSigningProblems.mockReturnValue(problems);
    const error = vi.spyOn(console, "error").mockImplementation(() => {});
    await import("./check-signing.js");
    return error.mock.calls.flat();
  }

  it("lets a build go on that can be signed", async () => {
    expect(await check([])).toEqual([]);
    expect(process.exitCode).toBe(0);
  });

  it("says what is missing, and fails", async () => {
    expect(await check(["No profile", "No certificate"])).toEqual([
      "- No profile",
      "- No certificate",
    ]);
    expect(process.exitCode).toBe(1);
  });
});

import { describe, expect, it } from "vitest";

import {
  basicShouldRevalidate,
  standardShouldRevalidate,
} from "#/core/infra/should-revalidate";

type Args = Parameters<typeof basicShouldRevalidate>[0];

function args(overrides: Partial<Args> & { current?: string; next?: string }) {
  const { current = "/a", next = "/a", ...rest } = overrides;
  return {
    currentUrl: new URL(current, "http://x"),
    nextUrl: new URL(next, "http://x"),
    currentParams: {},
    nextParams: {},
    defaultShouldRevalidate: true,
    formMethod: "POST",
    ...rest,
  } as Args;
}

describe("should revalidate", () => {
  for (const [name, fn] of [
    ["basic", basicShouldRevalidate],
    ["standard", standardShouldRevalidate],
  ] as const) {
    describe(name, () => {
      it("skips the edits that change nothing a loader shows", () => {
        for (const formAction of [
          "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          "/app/workspace/core/notes/update",
        ]) {
          expect(fn(args({ formAction }))).toBe(false);
        }
      });

      it("skips moving a time event's source about on the same page", () => {
        expect(
          fn(
            args({
              formMethod: "GET",
              current: "/a?view=week&sourceStartDate=2026-06-15",
              next: "/a?view=week&sourceStartDate=2026-06-16&sourceDurationMins=30",
            }),
          ),
        ).toBe(false);
      });

      it("reloads for anything else", () => {
        expect(fn(args({ formAction: "/app/workspace/apps/todos/1" }))).toBe(
          true,
        );
        expect(
          fn(
            args({
              formMethod: "GET",
              current: "/a?view=week",
              next: "/a?view=month",
            }),
          ),
        ).toBe(true);
        expect(fn(args({ formMethod: "GET", current: "/a", next: "/a" }))).toBe(
          true,
        );
        expect(
          fn(
            args({
              formMethod: "GET",
              current: "/a?sourceStartDate=1",
              next: "/b?sourceStartDate=2",
            }),
          ),
        ).toBe(true);
        expect(
          fn(
            args({
              current: "/a?sourceStartDate=1",
              next: "/a?sourceStartDate=2",
            }),
          ),
        ).toBe(true);
      });
    });
  }

  it("skips a docs edit only in the standard one", () => {
    const docs = args({ formAction: "/app/workspace/apps/docs/update-action" });

    expect(standardShouldRevalidate(docs)).toBe(false);
    expect(basicShouldRevalidate(docs)).toBe(true);
  });
});

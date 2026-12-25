// Cases every route page's tests have (ADR 0027): its error boundary for
// what its loader throws, and what its forms post to it.
//
//   const posts = recordPosts();
//   renderRoute(page, { path, loaderData, action: posts.action });
//   await user.click(screen.getByRole("button", { name: "Save" }));
//   expect(posts.last()).toMatchObject({ intent: "update" });
import { screen } from "@testing-library/react";
import type { ActionFunctionArgs } from "react-router";
import { expect, it } from "vitest";

import {
  type RouteModule,
  renderRoute,
  routeState,
} from "#/core/testing/render";

export interface LoadErrors {
  // The page's own path, and the pattern its route matches it with.
  path: string;
  pattern?: string;
  // What the page says for a 404, where it has something to find, and for
  // any other error.
  notFound?: string;
  error: string;
}

/** One case each for a loader that finds nothing and one that fails. */
export function itExplainsLoadErrors(page: RouteModule, about: LoadErrors) {
  const cases: Array<[number, string]> = [[500, about.error]];
  if (about.notFound !== undefined) {
    cases.unshift([404, about.notFound]);
  }
  it.each(cases)("explains a %s from its loader", async (status, message) => {
    renderRoute(page, {
      path: about.path,
      pattern: about.pattern,
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });
}

export interface RecordedPosts {
  // The page's action, which records each post and answers with `answer`.
  action: (args: ActionFunctionArgs) => Promise<unknown>;
  // Each post's fields, in order; a field given more than once is a list,
  // but for the intent of the button pressed.
  all: Array<Record<string, string | string[]>>;
  last: () => Record<string, string | string[]> | undefined;
}

/**
 * An action for the page that records what each post sends. It answers
 * `answer`, by default that all went well and the page stays: what a real
 * action answers when it does not move on.
 */
export function recordPosts(
  answer: unknown = { theType: "no-error-no-data" },
): RecordedPosts {
  const all: Array<Record<string, string | string[]>> = [];
  return {
    all,
    last: () => all[all.length - 1],
    action: async ({ request }) => {
      const fields: Record<string, string | string[]> = {};
      for (const [name, value] of await request.formData()) {
        const text = String(value);
        const before = fields[name];
        // The button pressed comes through twice in this DOM: React Router
        // adds it, and so does the form data it builds. A browser sends it
        // once.
        fields[name] =
          before === undefined || name === "intent"
            ? text
            : [...(Array.isArray(before) ? before : [before]), text];
      }
      all.push(fields);
      return answer;
    },
  };
}

// How long the page must stay as it is to count as settled: longer than a
// page waits before it acts on its query (a calendar slot, a tenth of a
// second in), so that what it does then is waited for too.
const QUIET_MS = 250;

/**
 * Waits until React Router is done moving the page shown, and stays done: a
 * page that writes to its own query (where a calendar slot starts, say) can
 * go through more than one move, and is busy during each. `search`, if
 * given, is a part of the query the page must have written by then.
 */
export async function untilSettled(search?: string): Promise<void> {
  let last = "";
  let since = performance.now();
  await expect
    .poll(
      () => {
        const state = routeState();
        const now = JSON.stringify(state);
        if (now !== last) {
          last = now;
          since = performance.now();
          return false;
        }
        return (
          state.navigation === "idle" &&
          (search === undefined || state.search.includes(search)) &&
          performance.now() - since >= QUIET_MS
        );
      },
      { interval: 50 },
    )
    .toBe(true);
}

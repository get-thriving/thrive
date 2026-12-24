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

import { type RouteModule, renderRoute } from "#/core/testing/render";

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

export function recordPosts(answer: unknown = null): RecordedPosts {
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

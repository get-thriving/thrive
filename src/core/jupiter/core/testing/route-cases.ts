// Cases that many route actions share, and what to read off their result, for
// the tests of route modules (ADR 0027):
//
//   it.each(PUBLISH_INTENTS)("does %s", async (intent, form, method, args) => {
//     apiClient.publish[method].mockResolvedValue({} as never);
//     const result = await action(actionArgs(PATH, { intent, ...form }, { id: "1" }));
//     expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
//     expect(locationOf(result)).toBe(PATH);
//   });
import type { WorkspaceFeature } from "@jupiter/webapi-client";
import type { ActionFunctionArgs } from "react-router";
import { type Mock, expect } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

/** The intents that publish an entity, the form they post, and the call they make. */
export const PUBLISH_INTENTS = [
  [
    "create-publish",
    { publishOwner: "owner-1" },
    "publishEntityCreate",
    { owner: "owner-1" },
  ],
  [
    "activate-publish",
    { publishEntityRefId: "90" },
    "publishEntityActivate",
    { ref_id: "90" },
  ],
  [
    "to-draft-publish",
    { publishEntityRefId: "90" },
    "publishEntityToDraft",
    { ref_id: "90" },
  ],
] as const;

/** Where a loader or action sends the browser, or `null` when it does not. */
export function locationOf(result: unknown): string | null {
  return result instanceof Response ? result.headers.get("Location") : null;
}

/** The intents that archive or remove an entity, and the method each one calls. */
export const ARCHIVE_AND_REMOVE_INTENTS = [
  ["archive", "Archive"],
  ["remove", "Remove"],
] as const;

/** Have the WebAPI find no tags and no contacts, as most entity pages ask for them. */
export function noTagsOrContacts() {
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
  apiClient.contacts.contactFind.mockResolvedValue({ contacts: [] } as never);
}

export interface PostCase {
  /** The page posted to. */
  path: string;
  /** The route's params. */
  params?: Record<string, string>;
  /** What the form posts. */
  form: Record<string, string | string[]>;
  /** The WebAPI method the action calls, as `service.method`. */
  calls: string;
  /** What it calls it with: compared with `toEqual`, so matchers work. */
  with: unknown;
  /** What the call gives back. Left out, an empty object. */
  returns?: unknown;
  /** Where the action sends the browser after, or `null` for nowhere. */
  to: string | null;
}

/**
 * Post a form to an action, check the WebAPI call it makes and where it goes
 * after, and give back its result:
 *
 *   await expectPost(action, {
 *     path: PATH, params: { id: "1" }, form: { intent: "archive" },
 *     calls: "chores.choreArchive", with: { ref_id: "1" }, to: "/app/workspace/apps/chores",
 *   });
 */
export async function expectPost(
  action: (args: ActionFunctionArgs) => unknown,
  post: PostCase,
): Promise<unknown> {
  const [service, method] = post.calls.split(".");
  const fake = (apiClient as unknown as Record<string, Record<string, Mock>>)[
    service
  ][method];
  fake.mockResolvedValue(post.returns ?? {});

  const result = await action(actionArgs(post.path, post.form, post.params));

  expect(fake).toHaveBeenCalledWith(post.with);
  expect(locationOf(result)).toBe(post.to);
  return result;
}

/** The posts that publish the entity of a page, each named by its intent, for `it.each`. */
export function publishPosts(
  path: string,
  params: Record<string, string> = {},
  to: string | null = path,
): Array<[string, PostCase]> {
  return PUBLISH_INTENTS.map(([intent, form, method, args]) => [
    intent,
    {
      path,
      params,
      form: { intent, ...form },
      calls: `publish.${method}`,
      with: args,
      to,
    },
  ]);
}

/**
 * Have the WebAPI's summaries give a workspace with the features `closed` off,
 * and an empty life plan, as the pages that ask for them expect.
 */
export function withSummaries(
  closed: WorkspaceFeature[] = [],
  overrides: Record<string, unknown> = {},
) {
  apiClient.application.getSummaries.mockResolvedValue({
    workspace: aWorkspace(closed),
    root_aspect: null,
    life_plan: null,
    aspects: [],
    chapters: [],
    goals: [],
    milestones: [],
    ...overrides,
  } as never);
}

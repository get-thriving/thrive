// Cases that many route actions share, and what to read off their result, for
// the tests of route modules (ADR 0027):
//
//   it.each(PUBLISH_INTENTS)("does %s", async (intent, form, method, args) => {
//     apiClient.publish[method].mockResolvedValue({} as never);
//     const result = await action(actionArgs(PATH, { intent, ...form }, { id: "1" }));
//     expect(apiClient.publish[method]).toHaveBeenCalledWith(args);
//     expect(locationOf(result)).toBe(PATH);
//   });
import { apiClient } from "#/core/testing/fake-api-client";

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

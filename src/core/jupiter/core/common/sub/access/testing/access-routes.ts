// The access routes of a doc, for a test (ADR 0027): Ada owns doc 3, Bob
// writes to it by a grant of its own, and Carol reads it by a grant on the
// "Projects" folder it is in.
import {
  AccessLevel,
  type AccessStatus,
  AccessStatusReason,
  type GetAccessForEntityEntry,
  type UserLight,
} from "@jupiter/webapi-client";
import { redirect } from "react-router";

import {
  aGlobalError,
  noErrorNoData,
  noErrorSomeData,
} from "#/core/infra/action-result";

export const ADA = {
  ref_id: "1",
  name: "Ada",
  email_address: "ada@example.com",
} as UserLight;
export const BOB = {
  ref_id: "2",
  name: "Bob",
  email_address: "bob@example.com",
} as UserLight;
export const CAROL = {
  ref_id: "3",
  name: "Carol",
  email_address: "carol@example.com",
} as UserLight;
export const DAN = {
  ref_id: "4",
  name: "Dan",
  email_address: "dan@example.com",
} as UserLight;

/** What Ada, Bob or Carol may do with the doc, and why. */
export function anAccessStatus(
  userRefId: string,
  accessLevel: AccessLevel,
  reason: AccessStatusReason = AccessStatusReason.GRANT,
  accessGrantRefId = `6${userRefId}`,
): AccessStatus {
  return {
    user_ref_id: userRefId,
    access_level: accessLevel,
    reason,
    access_grant_ref_id: accessGrantRefId,
    entity: "Doc:std:3",
  } as AccessStatus;
}

function anEntry(
  status: AccessStatus,
  grantedOn: string,
  sourceName?: string,
): GetAccessForEntityEntry {
  return {
    access_status: status,
    access_grant: {
      ref_id: status.access_grant_ref_id,
      entity: grantedOn,
      access_level: status.access_level,
    },
    source_entity_name: sourceName,
  } as GetAccessForEntityEntry;
}

export const ENTRIES: GetAccessForEntityEntry[] = [
  anEntry(anAccessStatus(ADA.ref_id, AccessLevel.OWNER), "Doc:std:3"),
  anEntry(anAccessStatus(BOB.ref_id, AccessLevel.WRITER), "Doc:std:3"),
  anEntry(
    anAccessStatus(
      CAROL.ref_id,
      AccessLevel.READER,
      AccessStatusReason.INHERITED,
    ),
    "Dir:std:8",
    "Projects",
  ),
];

type Form = Record<string, string>;

/** The routes, with what each was sent; `fail` makes the saves fail. */
export function accessRoutes(
  options: { entries?: GetAccessForEntityEntry[]; fail?: boolean } = {},
) {
  const loads: Array<Record<string, string>> = [];
  const searches: string[] = [];
  const sent: Record<"invite" | "remove" | "forget" | "update", Form[]> = {
    invite: [],
    remove: [],
    forget: [],
    update: [],
  };

  function saving(kind: keyof typeof sent) {
    return async ({ request }: { request: Request }) => {
      const form = Object.fromEntries(
        (await request.formData()).entries(),
      ) as Form;
      sent[kind].push(form);
      if (options.fail) {
        return aGlobalError(`Could not ${kind}`);
      }
      if (kind === "forget") {
        return redirect(form.returnLocation);
      }
      return noErrorNoData();
    };
  }

  return {
    loads,
    searches,
    sent,
    routes: [
      {
        path: "/app/workspace/core/access/get-access-for-entity",
        loader: ({ request }: { request: Request }) => {
          loads.push(
            Object.fromEntries(new URL(request.url).searchParams.entries()),
          );
          return {
            entries: options.entries ?? ENTRIES,
            users: [ADA, BOB, CAROL],
          };
        },
      },
      {
        path: "/app/workspace/core/access/search-for-user",
        loader: ({ request }: { request: Request }) => {
          const query = new URL(request.url).searchParams.get("query") ?? "";
          searches.push(query);
          return noErrorSomeData({
            users: [BOB, CAROL, DAN].filter((user) =>
              user.name.toLowerCase().includes(query.toLowerCase()),
            ),
          });
        },
      },
      { path: "/app/workspace/core/access/invite", action: saving("invite") },
      {
        path: "/app/workspace/core/access/remove-grant",
        action: saving("remove"),
      },
      {
        path: "/app/workspace/core/access/forget-grant",
        action: saving("forget"),
      },
      {
        path: "/app/workspace/core/access/update-grant",
        action: saving("update"),
      },
    ],
  };
}

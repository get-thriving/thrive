import { Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  personPutBackUpdateArgs,
  personSyncChanges,
} from "#/core/apps/prm/sub/person/sync-changes";
import { aPerson } from "#/core/apps/prm/testing/prm";

const WEEKLY = {
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: "easy",
} as never;

const contact = (name: string) => ({ ref_id: "c1", name }) as never;

function synced(name: string, params: unknown) {
  return {
    name: name as never,
    catch_up_params: params as never,
    synced_time: "2026-06-01T09:00:00Z" as never,
  };
}

describe("personSyncChanges", () => {
  it("is nothing for a person in sync", () => {
    expect(
      personSyncChanges(
        aPerson("1", { synced: synced("Grace", null) }),
        contact("Grace"),
      ),
    ).toEqual([]);
  });

  it("says when catch ups start, and the name its tasks get", () => {
    expect(
      personSyncChanges(
        aPerson("1", {
          catch_up_params: WEEKLY,
          synced: synced("Grace", null),
        }),
        contact("Grace Murray"),
      ),
    ).toEqual([
      { what: "Catch up", from: "no catch up", to: "Weekly" },
      { what: "Name", from: "Grace", to: "Grace Murray" },
    ]);
  });

  it("says what changes of the catch ups it has", () => {
    expect(
      personSyncChanges(
        aPerson("1", {
          catch_up_params: { ...(WEEKLY as object), eisen: Eisen.URGENT },
          synced: synced("Grace", WEEKLY),
        } as never),
        contact("Grace"),
      ).map((change) => change.what),
    ).toEqual(["Eisenhower"]);
  });
});

describe("personPutBackUpdateArgs", () => {
  it("puts back the name and catch up its tasks were made from", () => {
    const args = personPutBackUpdateArgs(
      aPerson("1", {
        catch_up_params: null,
        synced: synced("Grace", WEEKLY),
      }),
    );

    expect(args.name).toEqual({ should_change: true, value: "Grace" });
    expect(args.catch_up_period).toEqual({
      should_change: true,
      value: RecurringTaskPeriod.WEEKLY,
    });
    expect(args.catch_up_due_at_day).toEqual({
      should_change: true,
      value: null,
    });
    expect(args.circle_ref_ids).toEqual({ should_change: false });
  });

  it("stops the catch ups when its tasks had none", () => {
    expect(
      personPutBackUpdateArgs(
        aPerson("1", { catch_up_params: WEEKLY, synced: synced("G", null) }),
      ).catch_up_period,
    ).toEqual({ should_change: true, value: null });
  });
});

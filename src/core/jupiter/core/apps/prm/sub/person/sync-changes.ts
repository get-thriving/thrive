/**
 * What a sync of a person would carry to its tasks (ADR 0029): each of the
 * fields its catch up tasks copy, and the name its occasions' tasks copy too,
 * that differs between what they were last made from, `person.synced`, and
 * the person as it is now, under its contact's name.
 */
import type {
  Contact,
  Person,
  PersonUpdateArgs,
  RecurringTaskGenParams,
} from "@jupiter/webapi-client";

import { personNoUpdateArgs } from "#/core/apps/prm/sub/person/inline-rows";
import { periodName } from "#/core/common/recurring-task-period";
import type { SyncChange } from "#/core/common/sync-change";
import { SyncChanges } from "#/core/common/sync-change";

const caughtUp = (params: RecurringTaskGenParams | null | undefined) =>
  params ? periodName(params.period) : "no catch up";

/** The changes a sync would make, in the order the editor shows the rows. */
export function personSyncChanges(
  person: Person,
  contact: Contact,
): SyncChange[] {
  const was = person.synced.catch_up_params ?? null;
  const is = person.catch_up_params ?? null;
  const changes = new SyncChanges().add(
    "Catch up",
    caughtUp(was),
    caughtUp(is),
  );
  if (was === null || is === null) {
    // Its catch ups start or stop, and its occasions' tasks keep its name.
    return changes.add("Name", person.synced.name, contact.name).all;
  }
  return changes.addRecurringTask(
    { name: person.synced.name, is_key: false, gen_params: was },
    { name: contact.name, is_key: false, gen_params: is },
  ).all;
}

/**
 * The update that puts a person back as its tasks have it: what they were
 * last made from, which leaves it in sync again with nothing to make.
 */
export function personPutBackUpdateArgs(person: Person): PersonUpdateArgs {
  const synced = person.synced;
  const was = synced.catch_up_params ?? null;
  const to = <T>(value: T) => ({ should_change: true, value });
  return {
    ...personNoUpdateArgs(person.ref_id),
    name: to(synced.name),
    catch_up_period: to(was?.period ?? null),
    catch_up_eisen: to(was?.eisen ?? null),
    catch_up_difficulty: to(was?.difficulty ?? null),
    catch_up_actionable_from_day: to(was?.actionable_from_day ?? null),
    catch_up_actionable_from_month: to(was?.actionable_from_month ?? null),
    catch_up_due_at_day: to(was?.due_at_day ?? null),
    catch_up_due_at_month: to(was?.due_at_month ?? null),
  };
}

// People, their circles and occasions for a test, as the WebAPI sends them
// (ADR 0027).
import type {
  Birthday,
  Circle,
  CircleName,
  ContactName,
  EntityId,
  EntityName,
  Occasion,
  OccasionName,
  Person,
  Timestamp,
} from "@jupiter/webapi-client";
import { OccasionKind, Schedulability } from "@jupiter/webapi-client";

const CREATED = "2026-06-01T09:00:00Z" as Timestamp;

/** A person with no catch up. */
export function aPerson(
  refId: string,
  overrides: Partial<Person> = {},
): Person {
  const person: Omit<Person, "synced"> = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: `Person ${refId}` as EntityName,
    prm_ref_id: "1",
    catch_up_params: null,
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    sync_pending_since: null,
    ...overrides,
  };
  // In sync: its tasks were made from what it is, under its contact's name.
  return {
    synced: {
      name: person.name as string as ContactName,
      catch_up_params: person.catch_up_params,
      synced_time: person.last_modified_time,
    },
    ...person,
  };
}

/** A circle of people, by its name. */
export function aCircle(refId: string, name: string): Circle {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: name as CircleName,
    prm_ref_id: "1",
  };
}

/** A birthday of person 3, on a day like "12 Mar". */
export function anOccasion(
  refId: string,
  date: string,
  overrides: Partial<Occasion> = {},
): Occasion {
  const occasion: Omit<Occasion, "synced"> = {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: CREATED,
    last_modified_time: CREATED,
    name: `Occasion ${refId}` as OccasionName,
    person_ref_id: "3",
    kind: OccasionKind.BIRTHDAY,
    date: date as Birthday,
    scheduling_params: { schedulability: Schedulability.NOT_SCHEDULABLE },
    sync_pending_since: null,
    ...overrides,
  };
  // In sync: its tasks and blocks were made from what it is.
  return {
    synced: {
      name: occasion.name,
      kind: occasion.kind,
      date: occasion.date,
      synced_time: occasion.last_modified_time,
    },
    ...occasion,
  };
}

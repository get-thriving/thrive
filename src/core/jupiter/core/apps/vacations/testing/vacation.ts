// Vacations and travel wishes for a test, as the WebAPI sends them (ADR 0027).
import type {
  ADate,
  EntityId,
  Timestamp,
  TravelWish,
  TravelWishName,
  Vacation,
  VacationName,
} from "@jupiter/webapi-client";

/** A week by the sea, from 2026-07-01 to 2026-07-08. */
export function aVacation(
  refId: string,
  overrides: Partial<Vacation> = {},
): Vacation {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "By the sea" as VacationName,
    vacation_collection_ref_id: "1",
    start_date: "2026-07-01" as ADate,
    end_date: "2026-07-08" as ADate,
    ...overrides,
  };
}

/** The wish to see Lisbon. */
export function aTravelWish(
  refId: string,
  overrides: Partial<TravelWish> = {},
): TravelWish {
  return {
    ref_id: refId as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-06-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-06-01T09:00:00Z" as Timestamp,
    name: "See Lisbon" as TravelWishName,
    vacation_collection_ref_id: "1",
    ...overrides,
  };
}

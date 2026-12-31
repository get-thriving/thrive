// A published entity for a test, as the WebAPI sends it (ADR 0027): the
// share of a big plan, live.
import type {
  EntityId,
  EntityLink,
  PublishEntity,
  PublishEntityName,
  PublishExternalId,
  Timestamp,
} from "@jupiter/webapi-client";
import { NamedEntityTag, PublishEntityStatus } from "@jupiter/webapi-client";

export function aPublishEntity(
  overrides: Partial<PublishEntity> = {},
): PublishEntity {
  return {
    ref_id: "9" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    name: "Launch" as PublishEntityName,
    publish_domain_ref_id: "1",
    owner: `${NamedEntityTag.BIG_PLAN}:std:4` as EntityLink,
    external_id: "abc123" as PublishExternalId,
    status: PublishEntityStatus.ACTIVE,
    ...overrides,
  };
}

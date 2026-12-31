// A workspace for a test, as the WebAPI sends it (ADR 0027).
import type {
  EntityId,
  Timestamp,
  Workspace,
  WorkspaceName,
} from "@jupiter/webapi-client";
import { WorkspaceFeature } from "@jupiter/webapi-client";

/** A workspace with every feature open, but those in `closed`. */
export function aWorkspace(
  closed: WorkspaceFeature[] = [],
  overrides: Partial<Workspace> = {},
): Workspace {
  return {
    ref_id: "1" as EntityId,
    version: 1,
    archived: false,
    created_time: "2026-01-01T09:00:00Z" as Timestamp,
    last_modified_time: "2026-01-01T09:00:00Z" as Timestamp,
    name: "Work" as WorkspaceName,
    feature_flags: Object.fromEntries(
      Object.values(WorkspaceFeature).map((feature) => [
        feature,
        !closed.includes(feature),
      ]),
    ),
    ...overrides,
  };
}

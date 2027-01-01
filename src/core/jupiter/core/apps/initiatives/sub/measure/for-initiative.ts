/**
 * Making a metric, smart list, big plan, habit or chore for an initiative: its own
 * create page is opened with the initiative in the query, and comes back to set the
 * target of what it made.
 */
import { InitiativeMeasureRole } from "@jupiter/webapi-client";

import type {
  InitiativeSubjectLink,
  InitiativeSubjectTag,
} from "#/core/apps/initiatives/sub/measure/subject";
import { initiativeSubjectKind } from "#/core/apps/initiatives/sub/measure/subject";
import { entityLinkStd } from "#/core/common/entity-link";

const FOR_INITIATIVE_PARAM = "forInitiative";
const ROLE_PARAM = "initiativeRole";

/** Where to add an outcome or an effort, of something once it is picked. */
export function newMeasureLocation(
  initiativeRefId: string,
  role: InitiativeMeasureRole | null,
  subject?: InitiativeSubjectLink,
): string {
  const query = new URLSearchParams();
  if (role !== null) {
    query.set("role", role);
  }
  if (subject !== undefined) {
    query.set("subject", entityLinkStd(subject.tag, subject.refId));
  }
  const search = query.toString();
  return `/app/workspace/apps/initiatives/${initiativeRefId}/measures/new${
    search === "" ? "" : `?${search}`
  }`;
}

/** Where to pick the initiative to add something to. */
export function addToInitiativeLocation(
  subject: InitiativeSubjectLink,
): string {
  const query = new URLSearchParams({
    subject: entityLinkStd(subject.tag, subject.refId),
  });
  return `/app/workspace/apps/initiatives/add?${query}`;
}

/** The page that makes a new one of a kind, for an initiative. */
export function newSubjectLocation(
  tag: InitiativeSubjectTag,
  initiativeRefId: string,
  role: InitiativeMeasureRole | null,
): string {
  const query = new URLSearchParams({
    [FOR_INITIATIVE_PARAM]: initiativeRefId,
  });
  if (role !== null) {
    query.set(ROLE_PARAM, role);
  }
  return `${initiativeSubjectKind(tag).path}/new?${query}`;
}

/**
 * Where a create page goes after it made something for an initiative, or null when
 * it was not opened for one.
 */
export function madeForInitiativeLocation(
  url: URL,
  tag: InitiativeSubjectTag,
  refId: string,
): string | null {
  const initiativeRefId = url.searchParams.get(FOR_INITIATIVE_PARAM);
  // It goes in a path, so nothing but an id is taken from the query.
  if (initiativeRefId === null || !/^\d+$/u.test(initiativeRefId)) {
    return null;
  }
  const role = Object.values(InitiativeMeasureRole).find(
    (it) => it === url.searchParams.get(ROLE_PARAM),
  );
  return newMeasureLocation(initiativeRefId, role ?? null, { tag, refId });
}

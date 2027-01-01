/**
 * Making an initiative from somewhere else: its create page is opened with where it
 * goes in the life plan, or with something to put in it, in the query.
 */
import type { InitiativeSubjectLink } from "#/core/apps/initiatives/sub/measure/subject";
import { parseInitiativeSubject } from "#/core/apps/initiatives/sub/measure/subject";
import { newMeasureLocation } from "#/core/apps/initiatives/sub/measure/for-initiative";
import { entityLinkStd } from "#/core/common/entity-link";

const PATH = "/app/workspace/apps/initiatives/new";
const ASPECT_PARAM = "aspect";
const CHAPTER_PARAM = "chapter";
const GOAL_PARAM = "goal";
const SUBJECT_PARAM = "subject";

/** Where an initiative goes in the life plan. */
export interface InitiativePlace {
  aspectRefId: string;
  chapterRefId?: string;
  goalRefId?: string;
}

/** Where to make an initiative that goes in a place of the life plan. */
export function newInitiativeInLocation(place: InitiativePlace): string {
  const query = new URLSearchParams({ [ASPECT_PARAM]: place.aspectRefId });
  if (place.chapterRefId !== undefined) {
    query.set(CHAPTER_PARAM, place.chapterRefId);
  }
  if (place.goalRefId !== undefined) {
    query.set(GOAL_PARAM, place.goalRefId);
  }
  return `${PATH}?${query}`;
}

/** The place the create page was opened with, or null when it was not with one. */
export function initiativePlaceOf(url: URL): InitiativePlace | null {
  const aspectRefId = url.searchParams.get(ASPECT_PARAM);
  return aspectRefId === null
    ? null
    : {
        aspectRefId,
        chapterRefId: url.searchParams.get(CHAPTER_PARAM) ?? undefined,
        goalRefId: url.searchParams.get(GOAL_PARAM) ?? undefined,
      };
}

/** Where to make an initiative to put something in. */
export function newInitiativeForLocation(
  subject: InitiativeSubjectLink,
): string {
  const query = new URLSearchParams({
    [SUBJECT_PARAM]: entityLinkStd(subject.tag, subject.refId),
  });
  return `${PATH}?${query}`;
}

/**
 * Where the create page goes after it made an initiative: to the target of what it was
 * made for, or to the initiative.
 */
export function madeInitiativeLocation(
  url: URL,
  initiativeRefId: string,
): string {
  const subject = parseInitiativeSubject(
    url.searchParams.get(SUBJECT_PARAM) ?? "",
  );
  return subject === null
    ? `/app/workspace/apps/initiatives/${initiativeRefId}`
    : newMeasureLocation(initiativeRefId, null, subject);
}

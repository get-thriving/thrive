/** The kinds of things that can be an outcome or an effort of an initiative. */
import {
  InitiativeMeasureRole,
  NamedEntityTag,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { parseEntityLinkStd } from "#/core/common/entity-link";

/** In the order they are offered in. */
export const INITIATIVE_SUBJECT_TAGS = [
  NamedEntityTag.METRIC,
  NamedEntityTag.SMART_LIST,
  NamedEntityTag.BIG_PLAN,
  NamedEntityTag.HABIT,
  NamedEntityTag.CHORE,
] as const;

export type InitiativeSubjectTag = (typeof INITIATIVE_SUBJECT_TAGS)[number];

export interface InitiativeSubjectKind {
  name: string;
  feature: WorkspaceFeature;
  /** The role it has unless the user says another, as the WebAPI has it. */
  bias: InitiativeMeasureRole;
  /** Where its pages are. */
  path: string;
  /** What is after its id, when its properties are on a page under its own. */
  propertiesPath?: string;
}

const KINDS: Record<InitiativeSubjectTag, InitiativeSubjectKind> = {
  [NamedEntityTag.METRIC]: {
    name: "Metric",
    feature: WorkspaceFeature.METRICS,
    bias: InitiativeMeasureRole.OUTCOME,
    path: "/app/workspace/apps/metrics",
    propertiesPath: "/details",
  },
  [NamedEntityTag.SMART_LIST]: {
    name: "Smart list",
    feature: WorkspaceFeature.SMART_LISTS,
    bias: InitiativeMeasureRole.OUTCOME,
    path: "/app/workspace/apps/smart-lists",
    propertiesPath: "/details",
  },
  [NamedEntityTag.BIG_PLAN]: {
    name: "Big plan",
    feature: WorkspaceFeature.BIG_PLANS,
    bias: InitiativeMeasureRole.EFFORT,
    path: "/app/workspace/apps/big-plans",
  },
  [NamedEntityTag.HABIT]: {
    name: "Habit",
    feature: WorkspaceFeature.HABITS,
    bias: InitiativeMeasureRole.EFFORT,
    path: "/app/workspace/apps/habits/habits",
  },
  [NamedEntityTag.CHORE]: {
    name: "Chore",
    feature: WorkspaceFeature.CHORES,
    bias: InitiativeMeasureRole.EFFORT,
    path: "/app/workspace/apps/chores/chores",
  },
};

export function initiativeSubjectKind(
  tag: InitiativeSubjectTag,
): InitiativeSubjectKind {
  return KINDS[tag];
}

export interface InitiativeSubjectLink {
  tag: InitiativeSubjectTag;
  refId: string;
}

/** The page with the properties of one of these, which says what initiatives it is in. */
export function initiativeSubjectLocation(
  subject: InitiativeSubjectLink,
): string {
  const { path, propertiesPath } = initiativeSubjectKind(subject.tag);
  return `${path}/${subject.refId}${propertiesPath ?? ""}`;
}

/** What a link is to, or null when it is not to one of these. */
export function parseInitiativeSubject(
  link: string,
): InitiativeSubjectLink | null {
  let parsed;
  try {
    parsed = parseEntityLinkStd(link);
  } catch {
    return null;
  }
  const tag = INITIATIVE_SUBJECT_TAGS.find((it) => it === parsed.theType);
  return tag === undefined ? null : { tag, refId: parsed.refId };
}

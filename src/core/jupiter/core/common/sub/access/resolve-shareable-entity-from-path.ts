import { NamedEntityTag } from "@jupiter/webapi-client";

export interface ShareableEntityFromPath {
  entityType: NamedEntityTag;
  entityRefId: string;
}

/**
 * Infer a shareable crown entity from a workspace leaf URL.
 * Used by the access-denied UI to offer "ask for access" actions.
 */
export function resolveShareableEntityFromPath(
  pathname: string,
  params: Record<string, string | undefined>,
): ShareableEntityFromPath | null {
  const patterns: Array<{
    re: RegExp;
    entityType: NamedEntityTag;
    refId: (
      match: RegExpMatchArray,
      params: Record<string, string | undefined>,
    ) => string | undefined;
  }> = [
    {
      re: /^\/app\/workspace\/(?:apps\/)?todos\/([^/]+)$/,
      entityType: NamedEntityTag.TODO_TASK,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?time-plans\/([^/]+)$/,
      entityType: NamedEntityTag.TIME_PLAN,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/calendar\/schedule\/stream\/([^/]+)$/,
      entityType: NamedEntityTag.SCHEDULE_STREAM,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/calendar\/schedule\/event-in-day\/([^/]+)$/,
      entityType: NamedEntityTag.SCHEDULE_EVENT_IN_DAY,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/calendar\/schedule\/event-full-days\/([^/]+)$/,
      entityType: NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?habits\/stacks\/([^/]+)$/,
      entityType: NamedEntityTag.HABIT_STACK,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?habits\/habits\/([^/]+)$/,
      entityType: NamedEntityTag.HABIT,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?chores\/stacks\/([^/]+)$/,
      entityType: NamedEntityTag.CHORE_STACK,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?chores\/chores\/([^/]+)$/,
      entityType: NamedEntityTag.CHORE,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?big-plans\/([^/]+)$/,
      entityType: NamedEntityTag.BIG_PLAN,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?docs\/no-parent\/([^/]+)$/,
      entityType: NamedEntityTag.DOC,
      refId: (_m, p) => p.docId,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?docs\/([^/]+)\/doc\/([^/]+)$/,
      entityType: NamedEntityTag.DOC,
      refId: (_m, p) => p.docId,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?docs\/([^/]+)$/,
      entityType: NamedEntityTag.DIR,
      refId: (_m, p) => p.dirId,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?journals\/([^/]+)$/,
      entityType: NamedEntityTag.JOURNAL,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?vacations\/vacation\/([^/]+)$/,
      entityType: NamedEntityTag.VACATION,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?vacations\/wish-list\/([^/]+)$/,
      entityType: NamedEntityTag.TRAVEL_WISH,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?vacations\/([^/]+)$/,
      entityType: NamedEntityTag.VACATION,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?smart-lists\/([^/]+)$/,
      entityType: NamedEntityTag.SMART_LIST,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?metrics\/([^/]+)$/,
      entityType: NamedEntityTag.METRIC,
      refId: (_m, p) => p.id,
    },
    {
      re: /^\/app\/workspace\/(?:apps\/)?prm\/persons\/([^/]+)$/,
      entityType: NamedEntityTag.PERSON,
      refId: (_m, p) => p.id,
    },
  ];

  for (const pattern of patterns) {
    const match = pathname.match(pattern.re);
    if (match === null) {
      continue;
    }
    const entityRefId = pattern.refId(match, params) ?? match[1];
    if (entityRefId === undefined || entityRefId.length === 0) {
      return null;
    }
    // Skip non-entity doc routes such as settings / root-redirect.
    if (
      pattern.entityType === NamedEntityTag.DIR &&
      (entityRefId === "settings" ||
        entityRefId === "root-redirect" ||
        entityRefId === "new")
    ) {
      return null;
    }
    if (
      entityRefId === "new" ||
      entityRefId === "settings" ||
      entityRefId === "no-parent" ||
      entityRefId === "vacation" ||
      entityRefId === "wish-list" ||
      entityRefId === "new-from-wish" ||
      entityRefId === "habits" ||
      entityRefId === "stack" ||
      entityRefId === "stacks"
    ) {
      return null;
    }
    return {
      entityType: pattern.entityType,
      entityRefId,
    };
  }

  return null;
}

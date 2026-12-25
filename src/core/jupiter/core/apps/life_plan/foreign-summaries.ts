import type {
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Goal,
  GoalSummary,
} from "@jupiter/webapi-client";

// An entity shared from another workspace can be linked to aspects, chapters
// and goals of that workspace, which are not among the viewer's to choose from.
// They are added to those, so that what is linked can still be shown.

/** The entity loaded for a link, when it is the one linked. */
export function linkedOnly<T extends { ref_id: string }>(
  entity: T | null | undefined,
  refId: string | null | undefined,
): Array<T> {
  if (entity === undefined || entity === null || refId === undefined) {
    return [];
  }
  return entity.ref_id === refId ? [entity] : [];
}

function mergeForeign<
  E extends { ref_id: string },
  S extends { ref_id: string },
>(all: Array<S>, foreign: Array<E>, summaryOf: (entity: E) => S): Array<S> {
  const known = new Set(all.map((entry) => entry.ref_id));
  const added: Array<S> = [];
  for (const entity of foreign) {
    if (!known.has(entity.ref_id)) {
      known.add(entity.ref_id);
      added.push(summaryOf(entity));
    }
  }
  return added.length === 0 ? all : [...all, ...added];
}

/** The aspects to choose from, and the foreign ones, out of their tree. */
export function mergeForeignAspectSummaries(
  allAspects: Array<AspectSummary>,
  aspects: Array<Aspect>,
): Array<AspectSummary> {
  // Detached from the foreign parent chain, so the tree helpers still show it.
  return mergeForeign(allAspects, aspects, (aspect) => ({
    ref_id: aspect.ref_id,
    parent_aspect_ref_id: null,
    name: aspect.name,
    order_of_child_aspects: [],
  }));
}

/** The chapters to choose from, and the foreign ones. */
export function mergeForeignChapterSummaries(
  allChapters: Array<ChapterSummary>,
  chapters: Array<Chapter>,
): Array<ChapterSummary> {
  return mergeForeign(allChapters, chapters, (chapter) => ({
    ref_id: chapter.ref_id,
    name: chapter.name,
    start_date: chapter.start_date,
    end_date: chapter.end_date,
    aspect_ref_id: chapter.aspect_ref_id,
  }));
}

/** The goals to choose from, and the foreign ones. */
export function mergeForeignGoalSummaries(
  allGoals: Array<GoalSummary>,
  goals: Array<Goal>,
): Array<GoalSummary> {
  return mergeForeign(allGoals, goals, (goal) => ({
    ref_id: goal.ref_id,
    name: goal.name,
    aspect_ref_id: goal.aspect_ref_id,
    parent_goal_ref_id: goal.parent_goal_ref_id,
  }));
}

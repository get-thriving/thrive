import type {
  Aspect,
  AspectSummary,
  Chapter,
  ChapterSummary,
  Goal,
  GoalSummary,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  linkedOnly,
  mergeForeignAspectSummaries,
  mergeForeignChapterSummaries,
  mergeForeignGoalSummaries,
} from "#/core/apps/life_plan/foreign-summaries";

const MINE: AspectSummary = {
  ref_id: "1",
  parent_aspect_ref_id: null,
  name: "Health",
  order_of_child_aspects: [],
} as AspectSummary;

describe("the foreign summaries", () => {
  it("take the loaded entity only when it is the one linked", () => {
    const aspect = { ref_id: "7" } as Aspect;

    expect(linkedOnly(aspect, "7")).toEqual([aspect]);
    expect(linkedOnly(aspect, "8")).toEqual([]);
    expect(linkedOnly(aspect, null)).toEqual([]);
    expect(linkedOnly(aspect, undefined)).toEqual([]);
    expect(linkedOnly(null, "7")).toEqual([]);
    expect(linkedOnly(undefined, "7")).toEqual([]);
  });

  it("add a foreign aspect out of its tree, once", () => {
    const foreign = {
      ref_id: "7",
      parent_aspect_ref_id: "6",
      name: "Their health",
    } as Aspect;

    expect(
      mergeForeignAspectSummaries([MINE], [foreign, foreign, MINE as Aspect]),
    ).toEqual([
      MINE,
      {
        ref_id: "7",
        parent_aspect_ref_id: null,
        name: "Their health",
        order_of_child_aspects: [],
      },
    ]);
  });

  it("leave the list as it is when there is nothing to add", () => {
    const all = [MINE];

    expect(mergeForeignAspectSummaries(all, [MINE as Aspect])).toBe(all);
    expect(mergeForeignAspectSummaries(all, [])).toBe(all);
  });

  it("add foreign chapters and goals with what a summary shows", () => {
    const chapter = {
      ref_id: "c",
      name: "Youth",
      start_date: "2000-01-01",
      end_date: "2010-01-01",
      aspect_ref_id: "7",
    } as Chapter;
    const goal = {
      ref_id: "g",
      name: "Run",
      aspect_ref_id: "7",
      parent_goal_ref_id: null,
    } as Goal;

    expect(mergeForeignChapterSummaries([], [chapter])).toEqual([
      {
        ref_id: "c",
        name: "Youth",
        start_date: "2000-01-01",
        end_date: "2010-01-01",
        aspect_ref_id: "7",
      } as ChapterSummary,
    ]);
    expect(mergeForeignGoalSummaries([], [goal])).toEqual([
      {
        ref_id: "g",
        name: "Run",
        aspect_ref_id: "7",
        parent_goal_ref_id: null,
      } as GoalSummary,
    ]);
  });
});

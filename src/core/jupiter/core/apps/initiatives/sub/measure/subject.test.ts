import { InitiativeMeasureRole, NamedEntityTag } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import {
  INITIATIVE_SUBJECT_TAGS,
  initiativeSubjectKind,
  initiativeSubjectLocation,
  parseInitiativeSubject,
} from "#/core/apps/initiatives/sub/measure/subject";
import { workspaceEntityPlace } from "#/core/common/workspace-entity-path";

it("says where the pages of every kind are", () => {
  for (const tag of INITIATIVE_SUBJECT_TAGS) {
    expect(workspaceEntityPlace(tag, "4")?.path).toBe(
      `${initiativeSubjectKind(tag).path}/4`,
    );
  }
});

it("finds the properties of one, which some have on a page of their own", () => {
  expect(
    initiativeSubjectLocation({ tag: NamedEntityTag.HABIT, refId: "4" }),
  ).toBe("/app/workspace/apps/habits/habits/4");
  expect(
    initiativeSubjectLocation({ tag: NamedEntityTag.METRIC, refId: "4" }),
  ).toBe("/app/workspace/apps/metrics/4/details");
});

it("has metrics and lists for outcomes, and what is done for efforts", () => {
  const outcomes = INITIATIVE_SUBJECT_TAGS.filter(
    (tag) => initiativeSubjectKind(tag).bias === InitiativeMeasureRole.OUTCOME,
  );
  expect(outcomes).toEqual([NamedEntityTag.METRIC, NamedEntityTag.SMART_LIST]);
});

it("reads a link only to what can be one", () => {
  expect(parseInitiativeSubject("BigPlan:std:4")).toEqual({
    tag: NamedEntityTag.BIG_PLAN,
    refId: "4",
  });
  expect(parseInitiativeSubject("Journal:std:4")).toBeNull();
  expect(parseInitiativeSubject("nothing")).toBeNull();
});

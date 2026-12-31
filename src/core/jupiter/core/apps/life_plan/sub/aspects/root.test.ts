import type { AspectSummary } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  computeAspectDistanceFromRoot,
  computeAspectHierarchicalNameFromRoot,
  isRootAspect,
  shiftAspectDownInListOfChildren,
  shiftAspectUpInListOfChildren,
  sortAspectsByTreeOrder,
  withForeignAspects,
} from "#/core/apps/life_plan/sub/aspects/root";

function aspect(
  refId: string,
  name: string,
  parent: string | null,
  children: string[] = [],
): AspectSummary {
  return {
    ref_id: refId,
    name,
    parent_aspect_ref_id: parent,
    order_of_child_aspects: children,
  } as AspectSummary;
}

// Life
// ├── Health (h)
// │   ├── Sleep (s)
// │   └── Sport (p)
// └── Work (w)
const LIFE = aspect("l", "Life", null, ["h", "w"]);
const HEALTH = aspect("h", "Health", "l", ["p", "s"]);
const SLEEP = aspect("s", "Sleep", "h");
const SPORT = aspect("p", "Sport", "h");
const WORK = aspect("w", "Work", "l");
const BY_REF_ID = new Map(
  [LIFE, HEALTH, SLEEP, SPORT, WORK].map((it) => [it.ref_id, it]),
);

describe("aspects", () => {
  it("knows the root by its having no parent", () => {
    expect(isRootAspect(LIFE)).toBe(true);
    expect(isRootAspect(WORK)).toBe(false);
  });

  it("lists aspects as a tree, children in the order their parent keeps", () => {
    expect(
      sortAspectsByTreeOrder([WORK, SLEEP, LIFE, SPORT, HEALTH]).map(
        (it) => it.name,
      ),
    ).toEqual(["Life", "Health", "Sport", "Sleep", "Work"]);
    expect(sortAspectsByTreeOrder([])).toEqual([]);
  });

  it("names an aspect by its path from the root, and counts how deep it is", () => {
    expect(computeAspectHierarchicalNameFromRoot(SLEEP, BY_REF_ID)).toBe(
      "Life / Health / Sleep",
    );
    expect(computeAspectHierarchicalNameFromRoot(LIFE, BY_REF_ID)).toBe("Life");
    expect(computeAspectDistanceFromRoot(SLEEP, BY_REF_ID)).toBe(2);
    expect(computeAspectDistanceFromRoot(LIFE, BY_REF_ID)).toBe(0);
  });

  it("refuses an aspect whose parent it does not have", () => {
    expect(() =>
      computeAspectHierarchicalNameFromRoot(SLEEP, new Map()),
    ).toThrow("Invariant violation");
    expect(() => computeAspectDistanceFromRoot(SLEEP, new Map())).toThrow(
      "Invariant violation",
    );
  });

  it("moves an aspect up and down among its siblings", () => {
    const order = ["a", "b", "c"];
    const b = aspect("b", "B", "l");

    expect(shiftAspectUpInListOfChildren(b, order)).toEqual(["b", "a", "c"]);
    expect(shiftAspectDownInListOfChildren(b, order)).toEqual(["a", "c", "b"]);
    expect(shiftAspectUpInListOfChildren(aspect("a", "A", "l"), order)).toBe(
      order,
    );
    expect(shiftAspectDownInListOfChildren(aspect("c", "C", "l"), order)).toBe(
      order,
    );
    expect(() =>
      shiftAspectUpInListOfChildren(aspect("x", "X", "l"), order),
    ).toThrow("Invariant violation");
    expect(() =>
      shiftAspectDownInListOfChildren(aspect("x", "X", "l"), order),
    ).toThrow("Invariant violation");
  });
});

describe("withForeignAspects", () => {
  const LIFE = aspect("1", "Life", null);

  it("adds the aspects of shared entries after the viewer's, once, as roots", () => {
    const shared = { ref_id: "9", name: "Their garden" };

    expect(
      withForeignAspects([LIFE], [LIFE, shared, null, undefined, shared]),
    ).toEqual([
      LIFE,
      {
        ref_id: "9",
        parent_aspect_ref_id: null,
        name: "Their garden",
        order_of_child_aspects: [],
      },
    ]);
  });

  it("keeps the viewer's aspects when nothing is shared", () => {
    expect(withForeignAspects([LIFE], [LIFE])).toEqual([LIFE]);
  });
});

import type { Dir } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  collectDirRefIdsInSubtree,
  computeDirDepthFromRoot,
  isDirRoot,
  sortDirsByTreeOrder,
} from "#/core/apps/docs/sub/dir/root";

function dir(refId: string, name: string, parent?: string | null): Dir {
  return { ref_id: refId, name, parent_dir_ref_id: parent } as Dir;
}

// root
// ├── Work (w)
// │   ├── Projects (p)
// │   │   └── Archive (a)
// │   └── Notes (n)
// └── Home (h)
const ROOT = dir("r", "Root", null);
const WORK = dir("w", "Work", "r");
const PROJECTS = dir("p", "Projects", "w");
const ARCHIVE = dir("a", "Archive", "p");
const NOTES = dir("n", "Notes", "w");
const HOME = dir("h", "Home", "r");
const ALL = [ARCHIVE, HOME, NOTES, PROJECTS, ROOT, WORK];

describe("folders", () => {
  it("knows the root by its having no parent", () => {
    expect(isDirRoot(ROOT)).toBe(true);
    expect(isDirRoot(dir("x", "X", undefined))).toBe(true);
    expect(isDirRoot(WORK)).toBe(false);
  });

  it("counts how deep a folder is", () => {
    const byRefId = new Map(ALL.map((it) => [it.ref_id, it]));

    expect(computeDirDepthFromRoot(ROOT, byRefId)).toBe(0);
    expect(computeDirDepthFromRoot(HOME, byRefId)).toBe(1);
    expect(computeDirDepthFromRoot(ARCHIVE, byRefId)).toBe(3);
  });

  it("stops counting at a parent it does not have", () => {
    expect(computeDirDepthFromRoot(ARCHIVE, new Map())).toBe(1);
  });

  it("lists folders as a tree, each before its children, siblings by name", () => {
    expect(sortDirsByTreeOrder(ALL).map((it) => it.name)).toEqual([
      "Root",
      "Home",
      "Work",
      "Notes",
      "Projects",
      "Archive",
    ]);
  });

  it("collects a folder and everything under it", () => {
    expect(collectDirRefIdsInSubtree("w", ALL)).toEqual(
      new Set(["w", "p", "a", "n"]),
    );
    expect(collectDirRefIdsInSubtree("h", ALL)).toEqual(new Set(["h"]));
  });
});

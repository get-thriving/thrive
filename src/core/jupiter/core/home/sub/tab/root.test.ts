import type { EntityId, HomeConfig, HomeTab } from "@jupiter/webapi-client";
import { HomeTabTarget } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  shiftTabDownInListOfTabs,
  shiftTabUpInListOfTabs,
  sortAndFilterTabsByTheirOrder,
  sortTabsByOrder,
} from "#/core/home/sub/tab/root";

function tab(refId: string, target = HomeTabTarget.BIG_SCREEN): HomeTab {
  return { ref_id: refId, target } as HomeTab;
}

const ORDER = ["a", "b", "c"] as EntityId[];

describe("home tabs", () => {
  it("keeps the tabs of a screen, in its order", () => {
    const config = {
      order_of_tabs: {
        [HomeTabTarget.BIG_SCREEN]: ["c", "a"],
        [HomeTabTarget.SMALL_SCREEN]: ["b"],
      },
    } as unknown as HomeConfig;
    const tabs = [tab("a"), tab("b", HomeTabTarget.SMALL_SCREEN), tab("c")];

    expect(
      sortAndFilterTabsByTheirOrder(config, HomeTabTarget.BIG_SCREEN, tabs).map(
        (it) => it.ref_id,
      ),
    ).toEqual(["c", "a"]);
    expect(tabs.map((it) => it.ref_id)).toEqual(["a", "b", "c"]);
  });

  it("sorts tabs by an order, without changing the list", () => {
    const tabs = [tab("c"), tab("a"), tab("b")];

    expect(sortTabsByOrder(tabs, ORDER).map((it) => it.ref_id)).toEqual([
      "a",
      "b",
      "c",
    ]);
    expect(tabs[0].ref_id).toBe("c");
  });

  it("moves a tab up and down, not past the ends", () => {
    expect(shiftTabUpInListOfTabs(tab("b"), ORDER)).toEqual(["b", "a", "c"]);
    expect(shiftTabDownInListOfTabs(tab("b"), ORDER)).toEqual(["a", "c", "b"]);
    expect(shiftTabUpInListOfTabs(tab("a"), ORDER)).toBe(ORDER);
    expect(shiftTabDownInListOfTabs(tab("c"), ORDER)).toBe(ORDER);
    expect(() => shiftTabUpInListOfTabs(tab("x"), ORDER)).toThrow(
      "Invariant violation",
    );
    expect(() => shiftTabDownInListOfTabs(tab("x"), ORDER)).toThrow(
      "Invariant violation",
    );
  });
});

import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SampleRowView } from "~/components/sample-row-view";

function rowOf(row: Parameters<typeof SampleRowView>[0]["row"]) {
  return render(<SampleRowView row={row} />).container.firstElementChild!;
}

describe("a sample row", () => {
  it("is a plain row by default, with only its marker and its name", () => {
    const row = rowOf({ name: "Run", marker: "circle" });

    expect(row).toHaveAttribute("data-state", "normal");
    expect(row).not.toHaveAttribute("style");
    expect(row.querySelector("[data-shape]")).toHaveAttribute(
      "data-shape",
      "circle",
    );
    expect(row).toHaveTextContent("Run");
    expect(row.querySelector(".sample-streak")).toBeNull();
    expect(row.querySelector(".sample-row-meta")).toBeNull();
  });

  it("sits in by its indent, in its state", () => {
    const row = rowOf({
      name: "W47",
      marker: "square",
      indent: 30,
      state: "selected",
    });

    expect(row).toHaveAttribute("data-state", "selected");
    expect(row).toHaveStyle({ paddingLeft: "42px" });
  });

  it("draws a day of the streak for each character, and its note", () => {
    const row = rowOf({
      name: "Run",
      marker: "circle",
      streak: "x.-x",
      meta: "3 of 4",
    });

    expect(
      [...row.querySelectorAll(".sample-streak i")].map((day) =>
        day.getAttribute("data-day"),
      ),
    ).toEqual(["x", ".", "-", "x"]);
    expect(row.querySelector(".sample-row-meta")).toHaveTextContent("3 of 4");
  });
});

import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MatchSnippet } from "#/core/common/component/match-snippet";

function boldOf(container: HTMLElement): Array<string> {
  return Array.from(container.querySelectorAll("strong")).map(
    (node) => node.textContent ?? "",
  );
}

describe("MatchSnippet", () => {
  it("shows what was found in bold, and the rest as it is", () => {
    const { container } = render(
      <MatchSnippet snippet="Go [found]run[/found]ning at [found]dawn[/found]" />,
    );

    expect(container.textContent).toBe("Go running at dawn");
    expect(boldOf(container)).toEqual(["run", "dawn"]);
  });

  it("shows a snippet with nothing found as plain text", () => {
    const { container } = render(<MatchSnippet snippet="Plain" />);

    expect(container.textContent).toBe("Plain");
    expect(boldOf(container)).toEqual([]);
  });

  it("keeps a mark left open in bold to the end", () => {
    const { container } = render(<MatchSnippet snippet="a [found]b" />);

    expect(boldOf(container)).toEqual(["b"]);
  });
});

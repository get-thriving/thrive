import { render } from "@testing-library/react";
import { useRef } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { useStrataColumnItemKeys } from "#/core/infra/component/layout/use-strata-column-item-keys";
import { DEFAULT_KEY_BINDINGS } from "#/core/infra/strata/strata-key-defaults";

vi.mock("#/core/infra/component/use-strata-key-bindings", () => ({
  useStrataKeyBindings: () => DEFAULT_KEY_BINDINGS,
}));

function List({ sections = false }: { sections?: boolean }) {
  const ref = useRef<HTMLDivElement>(null);
  useStrataColumnItemKeys(ref);
  return (
    <section data-strata-column="" tabIndex={-1} id="column">
      <div ref={ref}>
        {sections && <div data-strata-section="" tabIndex={-1} />}
        <div data-strata-item="" tabIndex={-1} id="a">
          <a href="/items/a">A</a>
        </div>
        <div data-strata-item="" tabIndex={-1} id="b">
          <a href="/items/b">B</a>
        </div>
      </div>
    </section>
  );
}

function press(key: string) {
  window.dispatchEvent(new KeyboardEvent("keydown", { key, cancelable: true }));
}

function setUp(sections = false) {
  render(<List sections={sections} />);
  for (const item of document.querySelectorAll<HTMLElement>(
    "[data-strata-item]",
  )) {
    item.scrollIntoView = () => {};
  }
}

describe("useStrataColumnItemKeys", () => {
  afterEach(() => {
    window.sessionStorage.clear();
  });

  it("goes into the column's list and moves along it", () => {
    setUp();

    press("j");
    expect(document.activeElement?.id).toBe("a");
    press("j");
    expect(document.activeElement?.id).toBe("b");
    press("k");
    expect(document.activeElement?.id).toBe("a");
  });

  it("opens the first item for enter on the column itself", () => {
    setUp();
    const followed: string[] = [];
    document
      .querySelector<HTMLAnchorElement>("#a a")!
      .addEventListener("click", (event) => {
        event.preventDefault();
        followed.push("a");
      });
    document.getElementById("column")!.focus();

    press("Enter");

    expect(followed).toEqual(["a"]);
  });

  it("leaves a column with sections to its stack", () => {
    setUp(true);

    press("j");

    expect(document.activeElement).toBe(document.body);
  });
});

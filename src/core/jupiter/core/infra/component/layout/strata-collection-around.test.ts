import { afterEach, describe, expect, it } from "vitest";

import { strataCollectionAround } from "#/core/infra/component/layout/strata-collection-around";

describe("strataCollectionAround", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("is the collection the open item is in, and its place there", () => {
    document.body.innerHTML = `
      <section data-strata-column id="frame">
        <div data-strata-section>
          <div data-strata-item><a href="/notes/1">1</a></div>
        </div>
        <div data-strata-section>
          <div data-strata-item><a href="/habits/1">1</a></div>
          <div data-strata-item><button>No link</button></div>
          <div data-strata-item><a href="/habits/2">2</a></div>
          <div data-strata-item><a href="/habits/3">3</a></div>
        </div>
      </section>`;

    const around = strataCollectionAround(
      document.getElementById("frame")!,
      "/habits/2",
    );

    expect(around?.paths).toEqual(["/habits/1", "/habits/2", "/habits/3"]);
    expect(around?.position).toMatchObject({
      index: 1,
      number: 2,
      total: 3,
      previous: 0,
      next: 2,
    });
  });

  it("leaves out the items of a column nested inside, and is nothing when no item is open", () => {
    document.body.innerHTML = `
      <section data-strata-column id="frame">
        <section data-strata-column>
          <div data-strata-item><a href="/habits/2">2</a></div>
        </section>
      </section>`;

    expect(
      strataCollectionAround(document.getElementById("frame")!, "/habits/2"),
    ).toBeNull();
  });
});

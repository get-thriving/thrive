import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SiteFooter } from "~/components/site-footer";
import { SiteHeader } from "~/components/site-header";
import Home, { meta } from "~/routes/home";

/** Every `#section` that something on the site links to on the home page. */
function anchorsLinked(): string[] {
  const { container } = render(
    <>
      <SiteHeader />
      <Home />
      <SiteFooter />
    </>,
  );
  const hrefs = [...container.querySelectorAll("a")].map(
    (link) => link.getAttribute("href") ?? "",
  );
  return [
    ...new Set(
      hrefs
        .filter((href) => href.startsWith("#") || href.startsWith("/#"))
        .map((href) => href.slice(href.indexOf("#") + 1)),
    ),
  ];
}

describe("the home page", () => {
  it("is titled and described for search engines and shared links", () => {
    expect(meta()).toEqual([
      { title: "Thrive | Life Planning" },
      {
        name: "description",
        content: expect.stringContaining("life planning"),
      },
      { property: "og:title", content: "Thrive | Life Planning" },
      {
        property: "og:description",
        content: expect.stringContaining("life planning"),
      },
    ]);
  });

  it("has every section the site links to", () => {
    const anchors = anchorsLinked();
    render(<Home />);

    expect(anchors.length).toBeGreaterThan(3);
    expect(
      anchors.filter((id) => document.getElementById(id) === null),
    ).toEqual([]);
  });
});

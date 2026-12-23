import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { Layout, links } from "~/root";

vi.mock("react-router", async (importOriginal) => ({
  ...(await importOriginal<object>()),
  Links: () => null,
  Meta: () => null,
  Scripts: () => null,
  ScrollRestoration: () => null,
}));

describe("the root of the landing page", () => {
  it("has the site's icon", () => {
    expect(links()).toEqual([{ rel: "icon", href: expect.any(String) }]);
  });

  it("is in English, dark until the device is asked, and sets its scheme before it is drawn", () => {
    const html = renderToStaticMarkup(
      <Layout>
        <p>The page</p>
      </Layout>,
    );

    expect(html).toMatch(/^<html lang="en" data-color-scheme="dark"/u);
    expect(html).toContain('<meta charSet="utf-8"/>');
    expect(html).toContain("prefers-color-scheme: dark");
    expect(html.indexOf("prefers-color-scheme")).toBeLessThan(
      html.indexOf("<body>"),
    );
    expect(html).toContain("<body><p>The page</p></body>");
  });
});

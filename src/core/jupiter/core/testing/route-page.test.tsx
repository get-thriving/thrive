import { screen } from "@testing-library/react";
import { Form, useRouteError } from "react-router";
import { describe, expect, it } from "vitest";

import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";

function Explained() {
  const error = useRouteError() as Response;
  return <p>{error.status === 404 ? "Nothing here" : "It broke"}</p>;
}

const PAGE = {
  default: () => (
    <Form method="post">
      <input name="name" defaultValue="Laptop" />
      <input name="tag" defaultValue="a" />
      <input name="tag" defaultValue="b" />
      <button type="submit" name="intent" value="update">
        Save
      </button>
    </Form>
  ),
  ErrorBoundary: Explained,
};

describe("itExplainsLoadErrors", () => {
  itExplainsLoadErrors(PAGE, {
    path: "/things/1",
    pattern: "/things/:id",
    notFound: "Nothing here",
    error: "It broke",
  });
});

describe("itExplainsLoadErrors, for a page with nothing to find", () => {
  itExplainsLoadErrors(PAGE, { path: "/things/new", error: "It broke" });
});

describe("recordPosts", () => {
  it("records each post's fields, a repeated one as a list", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(PAGE, {
      path: "/things/1",
      action: posts.action,
    });

    expect(posts.last()).toBeUndefined();
    await user.click(await screen.findByRole("button", { name: "Save" }));
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect.poll(() => posts.all.length).toBe(2);
    expect(posts.last()).toEqual({
      name: "Laptop",
      tag: ["a", "b"],
      intent: "update",
    });
  });
});

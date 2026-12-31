import { screen } from "@testing-library/react";
import { useEffect } from "react";
import { Form, useRouteError, useSearchParams } from "react-router";
import { describe, expect, it } from "vitest";

import { renderRoute, routeState } from "#/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
  untilSettled,
} from "#/core/testing/route-page";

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

// Writes where it was opened into its own query, twice, as a calendar page does.
function WritesItsQuery() {
  const [query, setQuery] = useSearchParams();
  useEffect(() => {
    if (query.get("step") === null) {
      setQuery({ step: "1" }, { replace: true });
    } else if (query.get("step") === "1") {
      setQuery({ step: "2" }, { replace: true });
    }
  }, [query, setQuery]);
  return <p>Step {query.get("step") ?? "0"}</p>;
}

// Takes its slot a tenth of a second after it is shown, as a calendar's
// event page does.
function WritesItsQueryLater() {
  const [query, setQuery] = useSearchParams();
  useEffect(() => {
    const timer = setTimeout(
      () => setQuery({ slot: "9" }, { replace: true }),
      100,
    );
    return () => clearTimeout(timer);
  }, [setQuery]);
  return <p>Slot {query.get("slot") ?? "none"}</p>;
}

describe("untilSettled", () => {
  it("waits for a page to be done writing its query", async () => {
    renderRoute(
      { default: WritesItsQuery },
      { path: "/slots", loader: () => null },
    );

    await untilSettled("step=2");

    expect(routeState()).toEqual({
      pathname: "/slots",
      search: "?step=2",
      navigation: "idle",
    });
    expect(screen.getByText("Step 2")).toBeTruthy();
  });

  it("waits for what a page does a moment after it is shown", async () => {
    renderRoute(
      { default: WritesItsQueryLater },
      { path: "/slots", loader: () => null },
    );

    await untilSettled();

    expect(routeState().search).toBe("?slot=9");
    expect(screen.getByText("Slot 9")).toBeTruthy();
  });

  it("waits for a page that does not move", async () => {
    renderRoute(PAGE, { path: "/things/1" });

    await untilSettled();

    expect(routeState().pathname).toBe("/things/1");
  });
});

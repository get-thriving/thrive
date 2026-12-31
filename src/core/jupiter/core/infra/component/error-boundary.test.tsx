import { Env } from "@jupiter/webapi-client";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { createMemoryRouter, data, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";
import { z } from "zod";

import { GlobalPropertiesContext } from "#/core/config-client";
import {
  makeBranchErrorBoundary,
  makeLeafErrorBoundary,
  makeRootErrorBoundary,
  makeToolErrorBoundary,
  makeTrunkErrorBoundary,
} from "#/core/infra/component/error-boundary";
import {
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL,
  USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON,
} from "#/core/infra/errors";
import { Providers } from "#/core/testing/render";

function show(
  path: string,
  pattern: string,
  thrown: unknown,
  ErrorBoundary: () => React.ReactNode,
  options: {
    env?: Env;
    requestAccess?: (args: { request: Request }) => unknown;
  } = {},
) {
  const router = createMemoryRouter(
    [
      {
        path: pattern,
        loader: () => {
          throw thrown;
        },
        Component: () => null,
        ErrorBoundary: () => (
          <GlobalPropertiesContext.Provider
            value={
              { env: options.env ?? Env.PRODUCTION } as React.ContextType<
                typeof GlobalPropertiesContext
              >
            }
          >
            <Providers>
              <ErrorBoundary />
            </Providers>
          </GlobalPropertiesContext.Provider>
        ),
      },
      {
        path: "/app/workspace/core/access/request-access",
        action: options.requestAccess ?? (() => null),
      },
    ],
    { initialEntries: [path] },
  );
  render(<RouterProvider router={router} />);
}

const NOT_FOUND = data(null, { status: 404 });
const BROKEN = data({ detail: "the database is gone" }, { status: 500 });
const EXPIRED = data(null, { status: 426 });
const DENIED = data(
  { reason: USER_NOT_ALLOWED_ACCESS_TO_ENTITY_REASON },
  { status: 401 },
);

describe("makeRootErrorBoundary", () => {
  const Root = makeRootErrorBoundary({ error: () => "Could not load the app" });

  it("says what failed, with the details in development", async () => {
    show("/app", "/app", BROKEN, Root, { env: Env.LOCAL });

    expect(await screen.findByText("Could not load the app")).toBeTruthy();
    expect(screen.getByText(/the database is gone/u)).toBeTruthy();
  });

  it("keeps the details out of production", async () => {
    show("/app", "/app", new Error("a stack"), Root);

    expect(await screen.findByText("Could not load the app")).toBeTruthy();
    expect(screen.queryByText("a stack")).toBeNull();
  });

  it("asks to log in again when the session is over", async () => {
    show("/app", "/app", EXPIRED, Root);

    expect(
      await screen.findByText("Your session has expired! Login again!"),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Login" }).getAttribute("href"),
    ).toBe("/app/lifecycle/login/local/login");
  });

  it("says when it cannot tell what went wrong", async () => {
    show("/app", "/app", "a string", Root);

    expect(await screen.findByText("Unknown error!")).toBeTruthy();
  });

  it("has a label of its own when given none", async () => {
    show("/app", "/app", NOT_FOUND, makeRootErrorBoundary({}));

    expect(await screen.findByText("Error retrieving entity!")).toBeTruthy();
  });
});

describe("access denied", () => {
  it("asks the owner for access to what can be shared", async () => {
    const requestAccess = vi.fn(async ({ request }: { request: Request }) => {
      const form = await request.formData();
      expect(Object.fromEntries(form)).toEqual({
        entityType: expect.any(String),
        entityRefId: "7",
        accessLevel: "reader",
      });
      return { theType: "no-error-no-data" };
    });
    show(
      "/app/workspace/todos/7",
      "/app/workspace/todos/:id",
      DENIED,
      makeToolErrorBoundary(() => "Could not load the todo"),
      { requestAccess },
    );

    expect(
      await screen.findByText(USER_NOT_ALLOWED_ACCESS_TO_ENTITY_LABEL),
    ).toBeTruthy();
    await userEvent.click(
      screen.getByRole("button", { name: "Ask for read access" }),
    );

    expect(
      await screen.findByText(
        "Access request sent. The owner can review it in Collaboration.",
      ),
    ).toBeTruthy();
    expect(requestAccess).toHaveBeenCalledOnce();
  });

  it("offers nothing to ask for what cannot be shared", async () => {
    show(
      "/app/workspace/settings",
      "/app/workspace/settings",
      DENIED,
      makeToolErrorBoundary(() => "Could not load the settings"),
    );

    expect(await screen.findByText("Access Denied")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /access/u })).toBeNull();
  });
});

describe("the panels' boundaries", () => {
  const params = z.object({ id: z.string() });

  it("says a leaf was not found, by its params", async () => {
    show(
      "/app/workspace/habits/3",
      "/app/workspace/habits/:id",
      NOT_FOUND,
      makeLeafErrorBoundary("/app/workspace/habits", params, {
        notFound: (it) => `Could not find habit #${it.id}`,
      }),
    );

    expect(await screen.findByText("Could not find habit #3")).toBeTruthy();
  });

  it("says what failed in a branch, and where to go back to", async () => {
    show(
      "/app/workspace/habits/3",
      "/app/workspace/habits/:id",
      BROKEN,
      makeBranchErrorBoundary(
        (it) => `/app/workspace/habits?from=${it.id}`,
        params,
        { error: (it) => `Could not load habit #${it.id}` },
      ),
    );

    expect(await screen.findByText("Could not load habit #3")).toBeTruthy();
  });

  it("falls back on labels of its own", async () => {
    show(
      "/app/workspace/habits/3",
      "/app/workspace/habits/:id",
      NOT_FOUND,
      makeLeafErrorBoundary("/app/workspace/habits", params, {}),
    );

    expect(await screen.findByText("Could not find entity!")).toBeTruthy();
  });

  it("says what failed in a trunk", async () => {
    show(
      "/app/workspace/habits",
      "/app/workspace/habits",
      BROKEN,
      makeTrunkErrorBoundary("/app/workspace", {
        error: () => "Could not load the habits",
      }),
    );

    expect(await screen.findByText("Could not load the habits")).toBeTruthy();
  });

  it("says a trunk that is not there for the user is not there", async () => {
    show(
      "/app/workspace/admin",
      "/app/workspace/admin",
      NOT_FOUND,
      makeTrunkErrorBoundary("/app/workspace", {
        notFound: () => "Only for admins",
        error: () => "Could not load the admin pages",
      }),
    );

    expect(await screen.findByText("Only for admins")).toBeTruthy();
    expect(screen.queryByText("Could not load the admin pages")).toBeNull();
  });

  it("takes a missing trunk for a failure when it has no word for it", async () => {
    show(
      "/app/workspace/habits",
      "/app/workspace/habits",
      NOT_FOUND,
      makeTrunkErrorBoundary("/app/workspace", {
        error: () => "Could not load the habits",
      }),
    );

    expect(await screen.findByText("Could not load the habits")).toBeTruthy();
  });
});

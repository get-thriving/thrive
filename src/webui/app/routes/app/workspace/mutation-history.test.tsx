import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute, routeState } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  untilSettled,
} from "@jupiter/core/testing/route-page";

import * as page from "~/routes/app/workspace/mutation-history";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/mutation-history";

describe("the history of changes", () => {
  beforeEach(() => {
    apiClient.infra.getMutationInvocationHistory.mockResolvedValue({
      entries: [{ mutation_id: "m" }],
      users: [{ ref_id: "ada" }],
      total_cnt: 41,
      page_size: 20,
    } as never);
  });

  it("loads the first page", async () => {
    expect(await page.loader(loaderArgs(PATH))).toEqual({
      entries: [{ mutation_id: "m" }],
      users: [{ ref_id: "ada" }],
      totalCnt: 41,
      pageSize: 20,
    });
    expect(apiClient.infra.getMutationInvocationHistory).toHaveBeenCalledWith({
      retrieve_offset: undefined,
      retrieve_limit: undefined,
    });
  });

  it("loads the page asked for", async () => {
    await page.loader(loaderArgs(`${PATH}?offset=20&limit=20`));

    expect(apiClient.infra.getMutationInvocationHistory).toHaveBeenCalledWith({
      retrieve_offset: 20,
      retrieve_limit: 20,
    });
  });
});

describe("the history of changes, shown", () => {
  function anInvocation(overrides: Record<string, unknown> = {}) {
    return {
      mutation_id: "m1",
      mutation_name: "HabitCreateUseCase",
      timestamp: "2026-06-14T09:00:00Z",
      source: "web",
      user_ref_id: "u1",
      result: "success",
      args_str: '{"name": "Walk"}',
      error_str: null,
      ...overrides,
    };
  }

  it("says who ran what, and shows its arguments and its error on demand", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        entries: [
          anInvocation(),
          anInvocation({
            mutation_id: "m2",
            mutation_name: "ChoreUpdateUseCase",
            user_ref_id: "u9",
            result: "failure",
            error_str: "It broke",
          }),
        ],
        users: [{ ref_id: "u1", name: "Ann" }],
        totalCnt: 2,
        pageSize: 20,
      },
    });

    expect(
      (await screen.findByRole("link", { name: "HabitCreate" })).getAttribute(
        "href",
      ),
    ).toBe(`${PATH}/m1`);
    expect(screen.getByText("Ann").parentElement?.textContent).toBe(
      "Ann ran HabitCreate",
    );
    expect(screen.getByText("Unknown").parentElement?.textContent).toBe(
      "Unknown ran ChoreUpdate",
    );
    expect(screen.getByText("failure")).toBeTruthy();
    expect(screen.queryByRole("group")).toBeNull();

    await user.click(
      screen.getAllByRole("button", { name: "Show the arguments" })[0],
    );
    expect(
      screen.getAllByRole("button", { name: "Hide the arguments" }),
    ).toHaveLength(1);
    await user.click(screen.getByRole("button", { name: "Show the error" }));
    expect(screen.getByText("It broke")).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Hide the error" }),
    ).toHaveAttribute("aria-expanded", "true");
  });

  it("says when nothing was run", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { entries: [], users: [], totalCnt: 0, pageSize: 20 },
    });

    expect(
      await screen.findByText("No mutation invocations found."),
    ).toBeTruthy();
  });

  it("pages through the history, eliding the pages far from this one", async () => {
    const { user } = renderRoute(page, {
      path: `${PATH}?offset=100`,
      loaderData: {
        entries: [anInvocation()],
        users: [],
        totalCnt: 400,
        pageSize: 20,
      },
    });

    const pages = (await screen.findAllByRole("group"))[0];
    expect(
      Array.from(pages.querySelectorAll("button")).map((b) => b.textContent),
    ).toEqual(["1", "...", "3", "4", "5", "6", "7", "8", "9", "...", "20"]);

    await user.click(screen.getAllByRole("button", { name: "9" })[0]);
    await untilSettled("offset=160");

    await user.click(screen.getAllByRole("button", { name: "1" })[0]);
    await untilSettled();
    expect(routeState().search).toBe("");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error loading the mutation history! Please try again!",
  });
});

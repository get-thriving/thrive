import { screen, waitFor } from "@testing-library/react";
import { SnackbarProvider } from "notistack";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  REGEN_CHORE_ACTION,
  REGEN_HABIT_ACTION,
} from "#/core/apps/time_plans/store/regen";
import { useRegen } from "#/core/apps/time_plans/store/regen-offer";
import { renderWithProviders } from "#/core/testing/render";

function Offer() {
  const { regen, offerRegen } = useRegen();
  return (
    <>
      <button onClick={() => offerRegen("habit", "5", "Meditate")}>
        Offer
      </button>
      <button onClick={() => void regen("chore", "6")}>Regen</button>
    </>
  );
}

function answerWith(body: unknown, status = 200) {
  const fetchMock = vi
    .fn()
    .mockResolvedValue(new Response(JSON.stringify(body), { status }));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

function show() {
  return renderWithProviders(
    <SnackbarProvider>
      <Offer />
    </SnackbarProvider>,
    {
      path: "/app/workspace/apps/time-plans/9",
      routes: [],
    },
  );
}

describe("useRegen", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("offers to regenerate a habit's tasks once it was saved, and does on a click", async () => {
    const fetchMock = answerWith({ theType: "no-error-no-data" });
    const { user } = show();

    await user.click(screen.getByRole("button", { name: "Offer" }));
    expect(
      await screen.findByText(
        `The habit "Meditate" was saved. Its current tasks keep the old settings until they're regenerated.`,
      ),
    ).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Regenerate" }));

    await waitFor(() => expect(fetchMock).toHaveBeenCalled());
    const [action, init] = fetchMock.mock.calls[0];
    expect(action).toBe(REGEN_HABIT_ACTION);
    expect(String(init.body)).toBe("refId=5");
  });

  it("says when the tasks could not be regenerated", async () => {
    const fetchMock = answerWith({
      theType: "some-error-no-data",
      globalError: null,
      fieldErrors: {},
    });
    const { user } = show();

    await user.click(screen.getByRole("button", { name: "Regen" }));

    expect(
      await screen.findByText(
        "Could not regenerate the tasks! Please try again!",
      ),
    ).toBeTruthy();
    expect(fetchMock.mock.calls[0][0]).toBe(REGEN_CHORE_ACTION);
  });

  it("says what went wrong, when the server says", async () => {
    answerWith({
      theType: "some-error-no-data",
      globalError: "The chore is archived",
      fieldErrors: {},
    });
    const { user } = show();

    await user.click(screen.getByRole("button", { name: "Regen" }));

    expect(await screen.findByText("The chore is archived")).toBeTruthy();
  });
});

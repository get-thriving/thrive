import { screen, waitFor } from "@testing-library/react";
import { SnackbarProvider } from "notistack";
import type { ReactNode } from "react";
import { describe, expect, it } from "vitest";

import {
  aFieldError,
  aGlobalError,
  noErrorNoData,
} from "#/core/infra/action-result";
import {
  BetterFieldError,
  FieldError,
  GlobalError,
} from "#/core/infra/component/errors";
import { renderWithProviders } from "#/core/testing/render";

const INVALID = "The values supplied were invalid";

function withSnackbar(ui: ReactNode) {
  return renderWithProviders(<SnackbarProvider>{ui}</SnackbarProvider>);
}

describe("GlobalError", () => {
  it("shows the error of the form, and says so in a snackbar", async () => {
    withSnackbar(
      <GlobalError
        intent="update"
        actionResult={{ ...aGlobalError("It broke"), intent: "update" }}
      />,
    );

    expect(await screen.findByText("It broke")).toBeTruthy();
    expect(await screen.findByText(INVALID)).toBeTruthy();
  });

  it("shows nothing without an error, or for another intent", async () => {
    withSnackbar(
      <>
        <GlobalError actionResult={undefined} />
        <GlobalError actionResult={noErrorNoData()} />
        <GlobalError actionResult={aFieldError("name", "Bad")} />
        <GlobalError
          intent="archive"
          actionResult={{ ...aGlobalError("It broke"), intent: "update" }}
        />
        <p>page</p>
      </>,
    );

    await screen.findByText("page");
    await new Promise((resolve) => setTimeout(resolve, 10));
    expect(screen.queryByRole("alert")).toBeNull();
    expect(screen.queryByText(INVALID)).toBeNull();
  });
});

describe("FieldError", () => {
  it("shows the error of a field", async () => {
    withSnackbar(
      <FieldError
        actionResult={aFieldError("/name", "Too long")}
        fieldName="/name"
      />,
    );

    expect(await screen.findByText("Too long")).toBeTruthy();
    expect(await screen.findByText(INVALID)).toBeTruthy();
  });

  it("shows nothing for another field, or without an error", async () => {
    withSnackbar(
      <>
        <FieldError actionResult={undefined} fieldName="/name" />
        <FieldError actionResult={noErrorNoData()} fieldName="/name" />
        <FieldError
          actionResult={aFieldError("/icon", "Bad")}
          fieldName="/name"
        />
        <p>page</p>
      </>,
    );

    await screen.findByText("page");
    await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
    expect(screen.queryByText(INVALID)).toBeNull();
  });
});

describe("BetterFieldError", () => {
  it("is what a text field needs to show the error of its field", () => {
    expect(
      BetterFieldError({
        actionResult: aFieldError("/name", "Too long"),
        fieldName: "/name",
      }),
    ).toEqual({ error: true, helperText: "Too long" });
    expect(
      BetterFieldError({
        actionResult: aFieldError("/icon", "Bad"),
        fieldName: "/name",
      }),
    ).toEqual({});
    expect(
      BetterFieldError({ actionResult: noErrorNoData(), fieldName: "/name" }),
    ).toEqual({});
    expect(
      BetterFieldError({ actionResult: undefined, fieldName: "/name" }),
    ).toEqual({});
  });
});

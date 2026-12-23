import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { aFieldError, aGlobalError } from "#/core/infra/action-result";
import { LicenseUpload } from "#/core/licensing/components/license-upload";
import { MAX_LICENSE_FILE_BYTES } from "#/core/licensing/license-file";
import { renderWithProviders } from "#/core/testing/render";

function show(answer: unknown = { ok: true }, inputsEnabled = true) {
  const posted: Array<Record<string, string>> = [];
  const result = renderWithProviders(
    <LicenseUpload inputsEnabled={inputsEnabled} />,
    {
      path: "/app/workspace/admin/license",
      action: async ({ request }) => {
        posted.push(
          Object.fromEntries((await request.formData()).entries()) as Record<
            string,
            string
          >,
        );
        return answer;
      },
    },
  );
  return { ...result, posted };
}

function file(): HTMLInputElement {
  return document.getElementById("license-file") as HTMLInputElement;
}

describe("LicenseUpload", () => {
  it("sends the text of the chosen file, trimmed, as an upload", async () => {
    const { user, posted } = show();

    await user.upload(
      file(),
      new File(["  thrive-license.v1.abc.def\n"], "acme.thrive-license"),
    );

    await screen.findByText("Choose a license file");
    expect(posted).toEqual([
      { intent: "upload", token: "thrive-license.v1.abc.def" },
    ]);
  });

  it("refuses a file too big to be a license, without sending it", async () => {
    const { user, posted } = show();

    await user.upload(
      file(),
      new File(["x".repeat(MAX_LICENSE_FILE_BYTES + 1)], "big.thrive-license"),
    );

    expect((await screen.findByRole("alert")).textContent).toBe(
      "That is not a license file: it is too big.",
    );
    expect(posted).toEqual([]);
  });

  it("shows why a file was refused", async () => {
    const { user } = show(aFieldError("/token", "This is not a license"));

    await user.upload(
      file(),
      new File(["nonsense"], "notes.txt", { type: "text/plain" }),
    );

    expect(await screen.findByText("This is not a license")).toBeTruthy();
  });

  it("shows an error about the license as a whole", async () => {
    const { user } = show(aGlobalError("The license has expired"));

    await user.upload(
      file(),
      new File(["thrive-license.v1"], "old.txt", { type: "text/plain" }),
    );

    expect(await screen.findByText("The license has expired")).toBeTruthy();
  });

  it("takes no file when inputs are off", async () => {
    show({}, false);

    await screen.findByText("Choose a license file");
    expect(
      screen.getByText("Choose a license file").closest("label"),
    ).toHaveClass("Mui-disabled");
  });
});

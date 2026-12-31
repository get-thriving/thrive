import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { aGlobalError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";
import { AvatarPicker } from "#/core/users/components/avatar-picker";
import { prepareAvatarPicture } from "#/core/users/avatar-upload";

// Scaling a picture down takes a canvas, which the test browser has none of.
vi.mock("#/core/users/avatar-upload", async (importOriginal) => ({
  ...(await importOriginal<typeof import("#/core/users/avatar-upload")>()),
  prepareAvatarPicture: vi.fn(async (file: File) => file),
}));

function show(answer: unknown = { ok: true }, inputsEnabled = true) {
  const posted: Array<{ intent: string; picture: File }> = [];
  const result = renderWithProviders(
    <AvatarPicker
      name="Ada Lovelace"
      avatarUrl={undefined}
      inputsEnabled={inputsEnabled}
    />,
    {
      path: "/app/workspace/account",
      action: async ({ request }) => {
        const form = await request.formData();
        posted.push({
          intent: form.get("intent") as string,
          picture: form.get("picture") as File,
        });
        return answer;
      },
    },
  );
  return { ...result, posted };
}

function file(): HTMLInputElement {
  return document.getElementById("avatar-file") as HTMLInputElement;
}

afterEach(() => {
  vi.mocked(prepareAvatarPicture).mockClear();
});

describe("AvatarPicker", () => {
  it("shows the initials of a user with no picture", () => {
    show();

    expect(document.getElementById("avatar-preview")!.textContent).toBe("AL");
  });

  it("uploads the chosen picture, as it is prepared", async () => {
    const { user, posted } = show();

    await user.upload(
      file(),
      new File(["png"], "me.png", { type: "image/png" }),
    );

    await screen.findByText("Upload picture");
    expect(prepareAvatarPicture).toHaveBeenCalled();
    expect(posted.map((post) => [post.intent, post.picture.name])).toEqual([
      ["upload-avatar", "me.png"],
    ]);
  });

  it("refuses a picture still too big once prepared", async () => {
    vi.mocked(prepareAvatarPicture).mockResolvedValueOnce(
      new File([new Uint8Array(5 * 1024 * 1024)], "huge.png", {
        type: "image/png",
      }),
    );
    const { user, posted } = show();

    await user.upload(
      file(),
      new File(["png"], "huge.png", { type: "image/png" }),
    );

    expect((await screen.findByRole("alert")).textContent).toBe(
      "The picture is too big: at most 4 MB",
    );
    expect(posted).toEqual([]);
  });

  it("shows why the upload failed", async () => {
    const { user } = show(aGlobalError("That is not a picture"));

    await user.upload(
      file(),
      new File(["png"], "me.png", { type: "image/png" }),
    );

    expect(await screen.findByText("That is not a picture")).toBeTruthy();
  });

  it("takes no picture when inputs are off", async () => {
    show({}, false);

    expect(
      (await screen.findByText("Upload picture")).closest("label"),
    ).toHaveClass("Mui-disabled");
  });
});

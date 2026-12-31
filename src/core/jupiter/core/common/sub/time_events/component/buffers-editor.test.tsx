import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { TimeEventBuffersEditor } from "#/core/common/sub/time_events/component/buffers-editor";
import { aFieldError } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

describe("TimeEventBuffersEditor", () => {
  it("picks a buffer before and after, from the presets or typed in", async () => {
    const onBefore = vi.fn();
    const onAfter = vi.fn();
    const { user } = renderWithProviders(
      <TimeEventBuffersEditor
        inputsEnabled
        bufferBeforeMins={null}
        bufferAfterMins={10}
        onBufferBeforeMinsChange={onBefore}
        onBufferAfterMinsChange={onAfter}
        actionResult={aFieldError("/buffer_after_mins", "Too long")}
      />,
    );

    const [noneBefore, noneAfter] = await screen.findAllByRole("button", {
      name: "None",
    });
    expect(noneBefore.className).toContain("contained");
    expect(noneAfter.className).toContain("outlined");
    await user.click(noneAfter);
    expect(onAfter).toHaveBeenLastCalledWith(null);
    await user.click(screen.getAllByRole("button", { name: "5m" })[0]);
    expect(onBefore).toHaveBeenLastCalledWith(5);

    await user.type(
      screen.getByRole("spinbutton", { name: "Buffer Before (Mins)" }),
      "7",
    );
    expect(onBefore).toHaveBeenLastCalledWith(7);
    await user.clear(
      screen.getByRole("spinbutton", { name: "Buffer After (Mins)" }),
    );
    expect(onAfter).toHaveBeenLastCalledWith(null);
    expect(screen.getByText("Too long")).toBeTruthy();
  });
});

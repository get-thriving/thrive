import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import {
  AppDistribution,
  AppPlatform,
  AppShell,
  InboxTaskStatus,
} from "@jupiter/webapi-client";

import { InboxTaskStatusBigTag } from "#/core/common/sub/inbox_tasks/component/status-big-tag";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { renderWithProviders } from "#/core/testing/render";

describe("InboxTaskStatusBigTag", () => {
  it("names the status on a big screen, and shows its icon on a phone", async () => {
    renderWithProviders(
      <>
        <InboxTaskStatusBigTag status={InboxTaskStatus.DONE} />
        <FrontDoorInfoContext.Provider
          value={{
            clientVersion: "1",
            appShell: AppShell.BROWSER,
            appPlatform: AppPlatform.MOBILE_IOS,
            appDistribution: AppDistribution.WEB,
            initialWindowWidth: undefined,
          }}
        >
          <InboxTaskStatusBigTag status={InboxTaskStatus.DONE} />
        </FrontDoorInfoContext.Provider>
      </>,
    );

    expect(await screen.findByText("Done")).toBeTruthy();
    expect(screen.getByText("✅")).toBeTruthy();
  });
});

import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { useTurnOnNotifications } from "#/core/notifications/components/use-turn-on-notifications";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import {
  PUBLIC_KEY,
  PUSH_ADDRESS,
  stubBrowserPush,
  stubNoBrowserPush,
} from "#/core/notifications/testing/browser-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { aUser } from "#/core/users/testing/user";

afterEach(() => {
  vi.unstubAllGlobals();
});

/** Shows what the hook says, with a button that goes by it. */
function Probe(props: Parameters<typeof useTurnOnNotifications>[0]) {
  const { canTurnOn, whyNot, problem, busy, turnOn } =
    useTurnOnNotifications(props);
  return (
    <>
      <p>{whyNot}</p>
      <p>{problem}</p>
      <button disabled={!canTurnOn || busy} onClick={() => void turnOn()}>
        Turn on
      </button>
    </>
  );
}

function show(
  options: {
    answer?: unknown;
    appShell?: AppShell;
    publicKey?: string | null;
  } = {},
) {
  const posts = recordPosts(options.answer);
  const onTurnedOn = vi.fn();
  const rendered = renderWithProviders(
    <FrontDoorInfoContext.Provider
      value={{
        clientVersion: "1",
        appShell: options.appShell ?? AppShell.BROWSER,
        appPlatform: AppPlatform.DESKTOP_LINUX,
        appDistribution: AppDistribution.WEB,
      }}
    >
      <Probe
        publicKey={options.publicKey === undefined ? PUBLIC_KEY : null}
        onTurnedOn={onTurnedOn}
      />
    </FrontDoorInfoContext.Provider>,
    {
      routes: [
        {
          path: "/app/workspace/core/notifications/this-device",
          action: posts.action,
        },
      ],
    },
  );
  const turnOn = async () => {
    await waitFor(() => expect(screen.getByRole("button")).toBeEnabled());
    await rendered.user.click(screen.getByRole("button"));
  };
  return { posts, onTurnedOn, turnOn, ...rendered };
}

describe("useTurnOnNotifications", () => {
  it("subscribes the browser, and says where to push to", async () => {
    stubBrowserPush();
    const { posts, onTurnedOn, turnOn } = show();
    expect(onTurnedOn).not.toHaveBeenCalled();

    await turnOn();

    await waitFor(() => expect(onTurnedOn).toHaveBeenCalled());
    expect(posts.all).toEqual([
      {
        intent: "turn-on",
        pushAddress: PUSH_ADDRESS,
        mark: await pushAddressMark(aUser().ref_id, PUSH_ADDRESS),
      },
    ]);
  });

  it.each([
    ["with a message", { globalError: "Not here", fieldErrors: {} }],
    [
      "about the address",
      { globalError: null, fieldErrors: { a: "Not here" } },
    ],
  ])("says what was refused %s", async (_how, refused) => {
    stubBrowserPush();
    const { onTurnedOn, turnOn } = show({
      answer: { theType: "some-error-no-data", ...refused },
    });

    await turnOn();

    expect(await screen.findByText("Not here")).toBeTruthy();
    expect(onTurnedOn).not.toHaveBeenCalled();
  });

  it("can be tried again after the browser's question was closed", async () => {
    stubBrowserPush({ answer: "default" });
    const { posts, turnOn } = show();

    await turnOn();

    expect(await screen.findByText(/was not allowed/u)).toBeTruthy();
    expect(screen.getByRole("button")).toBeEnabled();
    expect(posts.all).toHaveLength(0);
  });

  it("says how to take a no back", async () => {
    stubBrowserPush({ answer: "denied" });
    const { turnOn } = show();

    await turnOn();

    expect(
      await screen.findByText(/are blocked in this browser/u),
    ).toBeTruthy();
    expect(screen.getByRole("button")).toBeDisabled();
  });

  it("says when the browser fails", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    const { serviceWorker } = stubBrowserPush();
    serviceWorker.register.mockRejectedValue(new Error("No"));
    const { turnOn } = show();

    await turnOn();

    expect(await screen.findByText(/could not turn/u)).toBeTruthy();
  });

  it("can't where there is no web push", async () => {
    stubBrowserPush();
    show({ publicKey: null });

    expect(await screen.findByText(/This browser can't/u)).toBeTruthy();
    expect(screen.getByRole("button")).toBeDisabled();
  });

  it.each([
    ["an iPhone's browser", "iPhone", AppShell.BROWSER, /Home Screen/u],
    ["one of our apps", "iPhone", AppShell.MOBILE_CAPACITOR, /The app can't/u],
    ["an old browser", "Old", AppShell.BROWSER, /This browser can't/u],
  ])("can't, and says why, on %s", async (_on, agent, appShell, why) => {
    stubNoBrowserPush(agent);
    show({ appShell });

    expect(await screen.findByText(why)).toBeTruthy();
    expect(screen.getByRole("button")).toBeDisabled();
  });
});

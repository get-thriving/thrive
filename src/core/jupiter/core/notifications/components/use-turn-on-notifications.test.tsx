import { AppPlatform, AppShell, PushChannel } from "@jupiter/webapi-client";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { FrontDoorInfo } from "#/core/frontdoor";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import { useTurnOnNotifications } from "#/core/notifications/components/use-turn-on-notifications";
import { pushAddressMark } from "#/core/notifications/push-address-mark";
import {
  PUSH_ADDRESS,
  stubBrowserPush,
  stubNoBrowserPush,
} from "#/core/notifications/testing/browser-push";
import {
  A_DEVICE_TOKEN,
  anApp,
  anOffering,
  PushNotifications,
  stubPhonePush,
} from "#/core/notifications/testing/phone-push";
import { renderWithProviders } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";
import { aUser } from "#/core/users/testing/user";

vi.mock(
  "@capacitor/push-notifications",
  () => import("#/core/notifications/testing/phone-push"),
);

beforeEach(() => {
  window.localStorage.clear();
});

afterEach(() => {
  vi.unstubAllGlobals();
});

const A_BROWSER = anApp({
  appShell: AppShell.BROWSER,
  appPlatform: AppPlatform.DESKTOP_LINUX,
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
    frontDoor?: FrontDoorInfo;
    channels?: PushChannel[];
  } = {},
) {
  const posts = recordPosts(options.answer);
  const onTurnedOn = vi.fn();
  const { channels = Object.values(PushChannel) } = options;
  const offering = anOffering({ channels });
  const rendered = renderWithProviders(
    <FrontDoorInfoContext.Provider value={options.frontDoor ?? A_BROWSER}>
      <Probe offering={offering} onTurnedOn={onTurnedOn} />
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

    expect(await screen.findByText(/could not be turned on/u)).toBeTruthy();
  });

  it.each([
    ["an iPhone's browser", "iPhone", /Home Screen/u],
    ["an old browser", "Old", /This browser can't/u],
  ])("can't, and says why, on %s", async (_on, agent, why) => {
    stubNoBrowserPush(agent);
    show();

    expect(await screen.findByText(why)).toBeTruthy();
    expect(screen.getByRole("button")).toBeDisabled();
  });

  it("registers the phone in the mobile app", async () => {
    stubPhonePush();
    const { posts, onTurnedOn, turnOn } = show({ frontDoor: anApp() });

    await turnOn();

    await waitFor(() => expect(onTurnedOn).toHaveBeenCalled());
    expect(posts.last()).toMatchObject({
      intent: "turn-on",
      pushAddress: `apple ${A_DEVICE_TOKEN}`,
    });
  });

  it.each([
    ["is too old", { frontDoor: anApp({ shellFeatures: [] }) }, /Update it/u],
    [
      "has no channel on this instance",
      { frontDoor: anApp(), channels: [PushChannel.WEB_PUSH] },
      /The app can't/u,
    ],
  ])("can't when the app %s", async (_what, options, why) => {
    stubPhonePush();
    show(options);

    expect(await screen.findByText(why)).toBeTruthy();
    expect(screen.getByRole("button")).toBeDisabled();
  });

  it("notices that they were allowed in the settings of the phone", async () => {
    stubPhonePush({ permission: "denied" });
    show({ frontDoor: anApp() });
    expect(await screen.findByText(/turned off on this device/u)).toBeTruthy();

    stubPhonePush({ permission: "granted" });
    fireEvent(document, new Event("visibilitychange"));

    await waitFor(() => expect(screen.getByRole("button")).toBeEnabled());
  });

  it("does not ask the phone on the way out of the app", async () => {
    stubPhonePush({ permission: "denied" });
    show({ frontDoor: anApp() });
    await screen.findByText(/turned off on this device/u);
    const asked = PushNotifications.checkPermissions.mock.calls.length;

    vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
    fireEvent(document, new Event("visibilitychange"));

    expect(PushNotifications.checkPermissions).toHaveBeenCalledTimes(asked);
  });

  it("can't when the phone can't say, and logs it", async () => {
    stubPhonePush();
    PushNotifications.checkPermissions.mockRejectedValue(new Error("No"));
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    show({ frontDoor: anApp() });

    await waitFor(() => expect(logged).toHaveBeenCalled());
    expect(screen.getByRole("button")).toBeDisabled();
  });
});

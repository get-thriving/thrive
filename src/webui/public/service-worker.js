// Shows the notifications we push to a browser, and opens Thrive on a click
// (ADR 0032). It does only that: it caches nothing and handles no fetch, so it
// never stands between the app and the server.
//
// The browser wakes it with no page open, so it can't count on one, and it
// never calls the server: all it needs is in the push.

const HOME = "/app/workspace";

self.addEventListener("install", () => {
  // There is nothing an older version holds on to, so a new one starts at once.
  self.skipWaiting();
});

self.addEventListener("push", (event) => {
  const { title, text, path } = readPush(event.data);
  event.waitUntil(
    self.registration.showNotification(title, {
      body: text,
      icon: "/logo.png",
      data: { path },
    }),
  );
});

self.addEventListener("notificationclick", (event) => {
  event.notification.close();
  event.waitUntil(open(event.notification.data?.path));
});

/** What a push says. A browser wants something shown for each, so never nothing. */
function readPush(data) {
  try {
    const { title, text, path } = data.json();
    return { title: title || "Thrive", text: text || "", path };
  } catch {
    return { title: "Thrive", text: "Open Thrive to see what is new." };
  }
}

/** Goes to the tab that is on the page already, or else opens one. */
async function open(path) {
  const url = urlWithinThrive(path);
  const tabs = await self.clients.matchAll({
    type: "window",
    // A tab from before this worker was there counts too.
    includeUncontrolled: true,
  });
  // Another tab is left as it is: something may be half written there.
  const there = tabs.find((tab) => new URL(tab.url).pathname === url.pathname);
  return there ? there.focus() : self.clients.openWindow(url.href);
}

/** A page of ours, whatever the push says. */
function urlWithinThrive(path) {
  const home = new URL(HOME, self.location.origin);
  try {
    const url = new URL(path ?? HOME, self.location.origin);
    return url.origin === home.origin ? url : home;
  } catch {
    return home;
  }
}

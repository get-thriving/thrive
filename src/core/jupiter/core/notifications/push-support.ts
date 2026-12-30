/** Whether the device can get our pushes, and if not, why (ADR 0032). */
export enum PushSupport {
  READY = "ready",
  // The person said no, which only they can take back, in the browser.
  BLOCKED = "blocked",
  // The same in the app, where it is in the settings of the phone.
  BLOCKED_IN_APP = "blocked-in-app",
  // An iPhone or an iPad only gives a page pushes once it is on the Home Screen.
  NEEDS_HOME_SCREEN = "needs-home-screen",
  // A build of the app from before it could.
  OUTDATED_APP = "outdated-app",
  // An app of ours that has no way to get them yet.
  NOT_IN_APP = "not-in-app",
  NONE = "none",
}

import * as Sentry from "@sentry/react-router";

/**
 * Who an event is about, as Sentry counts it (ADR 0025): the opaque ids of the
 * user and of the workspace, which say how many people a failure reached and
 * whether it is one workspace or all of them. Never an email, a name or an
 * address, and nothing at all where nobody is logged in.
 */
export interface SentryIdentity {
  userId: string;
  workspaceId: string;
}

/** The workspace is a tag, as Sentry has no notion of one. */
const WORKSPACE_TAG = "workspace_id";

/** Names the events and log lines of the request being handled. Call from a loader. */
export function tagRequestWithIdentity(identity: SentryIdentity): void {
  const scope = Sentry.getIsolationScope();
  scope.setUser({ id: identity.userId });
  scope.setTag(WORKSPACE_TAG, identity.workspaceId);
  // Log lines carry attributes, not tags, and the user only where the SDK is
  // told it may attach one, which it is not.
  scope.setAttributes({
    "user.id": identity.userId,
    [WORKSPACE_TAG]: identity.workspaceId,
  });
}

/** Names the events of this browser session. Call from an effect. */
export function tagBrowserWithIdentity(identity: SentryIdentity): void {
  Sentry.setUser({ id: identity.userId });
  Sentry.setTag(WORKSPACE_TAG, identity.workspaceId);
}

/** Takes the names off again, for when the user logs out without a reload. */
export function clearBrowserIdentity(): void {
  Sentry.setUser(null);
  Sentry.setTag(WORKSPACE_TAG, undefined);
}

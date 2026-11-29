import { useContext } from "react";

import { GlobalPropertiesContext } from "#/core/config-client";
import { hasOpenSignUp } from "#/core/hosting";

/**
 * Whether the pages for someone with no account can send them to start a
 * workspace of their own. Not on self-hosted, where people join through an
 * invite from an admin.
 */
export function useCanStartWorkspace(): boolean {
  const globalProperties = useContext(GlobalPropertiesContext);
  return hasOpenSignUp(globalProperties.hosting);
}

import type { ADate, ApiClient } from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { redirect } from "react-router";

import { GLOBAL_PROPERTIES } from "#/core/config-server";
import { loadFrontDoorInfo } from "#/core/frontdoor.server";
import { bigScreenFor } from "#/core/infra/big-screen";

/** The theme's `md` breakpoint, which is MUI's. */
const MD_BREAKPOINT_PX = 900;

/**
 * A list whose entries open beside it (journals, time plans, metrics, smart
 * lists and so on) is never open on its own. Loaded as a page at `trunkPath`,
 * without one of its entries, it goes on to the entry `pick` gives the path of,
 * for the user and their today, keeping the query (the filters of the list) as
 * it is. This throws that redirect, so call it outside of any `try` that turns
 * what is thrown into an error.
 *
 * It is done here, before the page is sent, and not once the page has started:
 * a click made on the list before it is ready would be undone by it. Moving
 * about within the app is left to `useOpenDefaultBranch`.
 *
 * Not on a phone, where the list is a screen of its own. A desktop browser is
 * taken to be wide, as it is on its first paint.
 */
export async function openDefaultBranch(
  request: Request,
  apiClient: ApiClient,
  trunkPath: string,
  pick: (today: ADate, userRefId: string) => string | undefined,
): Promise<void> {
  const url = new URL(request.url);
  if (
    request.headers.get("Sec-Fetch-Dest") !== "document" ||
    url.pathname.replace(/\/+$/, "") !== trunkPath
  ) {
    return;
  }
  const frontDoor = await loadFrontDoorInfo(
    GLOBAL_PROPERTIES.version,
    request.headers.get("Cookie"),
    request.headers.get("User-Agent"),
  );
  if (!bigScreenFor(frontDoor, MD_BREAKPOINT_PX, true)) {
    return;
  }
  const { user } = await apiClient.application.loadTopLevelInfo({});
  if (!user) {
    return;
  }
  const today = DateTime.local({ zone: user.timezone }).toISODate() as ADate;
  const to = pick(today, user.ref_id);
  if (to === undefined) {
    return;
  }
  throw redirect(`${to}${url.search}`);
}

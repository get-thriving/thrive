import { useEffect } from "react";
import {
  useLocation,
  useNavigate,
  useNavigation,
  useOutlet,
} from "react-router";

import { useBigScreen } from "#/core/infra/component/use-big-screen";

/**
 * A list whose entries open beside it (journals, time plans, metrics, smart
 * lists and so on) is never open on its own: opened without one of its entries,
 * it goes on to `to`, the latest or the first of them, keeping the query (the
 * filters of the list) as it is. The place it was opened at is replaced, so
 * going back does not come here again.
 *
 * Not on a phone, where the list is a screen of its own, which going back
 * from an entry leads to. Nor while the page is already on its way somewhere,
 * such as to making a new one: where the user goes wins.
 *
 * This is for moving about within the app. A page loaded at the list is sent
 * on by its loader, with `openDefaultBranch`, before it starts.
 */
export function useOpenDefaultBranch(to: string | undefined) {
  const outlet = useOutlet();
  const isBigScreen = useBigScreen();
  const navigate = useNavigate();
  const navigation = useNavigation();
  const location = useLocation();
  const alone = outlet === null;
  const idle = navigation.state === "idle";

  useEffect(() => {
    if (!alone || !idle || !isBigScreen || to === undefined) {
      return;
    }
    navigate({ pathname: to, search: location.search }, { replace: true });
  }, [alone, idle, isBigScreen, to, navigate, location.search]);
}

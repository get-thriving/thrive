import { LinearProgress } from "@mui/material";
import { useEffect, useState } from "react";
import { useNavigation } from "react-router";

// A navigation that finishes this fast shows no bar, so quick ones don't flash.
const SHOW_AFTER_MS = 150;

/**
 * A thin bar along the lower edge of the app bar while React Router is loading
 * the next page or submitting a form. The old page stays on screen until the new
 * one's loader is done, so without it a slow loader looks like nothing happened.
 *
 * Render it inside a SmartAppBar: it lies over the app bar's bottom hairline,
 * which stays put on every page, where the eye already rests.
 */
export function NavigationProgress() {
  const navigation = useNavigation();
  const busy = navigation.state !== "idle";
  const [show, setShow] = useState(false);

  useEffect(() => {
    if (!busy) {
      setShow(false);
      return;
    }
    const timer = setTimeout(() => setShow(true), SHOW_AFTER_MS);
    return () => clearTimeout(timer);
  }, [busy]);

  if (!show) {
    return null;
  }

  return (
    <LinearProgress
      aria-label="Loading"
      sx={{
        position: "absolute",
        // Over the app bar's 1px bottom border, half of it inside the bar.
        bottom: "-1px",
        left: 0,
        right: 0,
        height: 2,
        zIndex: 1,
      }}
    />
  );
}

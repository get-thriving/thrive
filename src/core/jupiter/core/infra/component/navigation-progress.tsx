import { LinearProgress } from "@mui/material";
import { useEffect, useState } from "react";
import { useNavigation } from "react-router";

// A navigation that finishes this fast shows no bar, so quick ones don't flash.
const SHOW_AFTER_MS = 150;

/**
 * A thin bar along the top of the screen while React Router is loading the
 * next page or submitting a form. The old page stays on screen until the new
 * one's loader is done, so without it a slow loader looks like nothing happened.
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
        position: "fixed",
        top: "env(safe-area-inset-top)",
        left: 0,
        right: 0,
        height: 2,
        // Above the app bar, which sits above the drawer.
        zIndex: (theme) => theme.zIndex.drawer + 11,
      }}
    />
  );
}

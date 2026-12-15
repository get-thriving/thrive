import { useEffect, useState } from "react";
import { strataColors } from "#/core/infra/component/strata-tokens";

// How long the screen takes to fade out once the page is ready.
const FADE_OUT_MS = 200;
// If the page never says it is ready (its scripts failed to load, say), the
// screen goes away on its own after this long, so it can't hide a page that
// is there for good.
const GIVE_UP_AFTER_S = 20;

// In a style element rather than MUI's sx, because the server renders it and
// it must look right before any script runs. It matches the
// frontdoor-redirect-hack pages, which come just before it.
const CSS = `
.startup-loading {
  position: fixed;
  inset: 0;
  z-index: 10000;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 20px;
  padding: env(safe-area-inset-top) env(safe-area-inset-right)
    env(safe-area-inset-bottom) env(safe-area-inset-left);
  box-sizing: border-box;
  background-color: ${strataColors.ground};
  transition: opacity ${FADE_OUT_MS}ms ease-out;
  animation: startup-loading-give-up ${FADE_OUT_MS}ms ease-out
    ${GIVE_UP_AFTER_S}s forwards;
}
.startup-loading img {
  width: 56px;
  height: 56px;
}
.startup-loading-bar {
  position: relative;
  width: 120px;
  height: 3px;
  border-radius: 2px;
  overflow: hidden;
  background-color: ${strataColors.amberTint};
}
.startup-loading-bar::after {
  content: "";
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  width: 40%;
  border-radius: 2px;
  background-color: ${strataColors.amber};
  animation: startup-loading-slide 1.1s ease-in-out infinite;
}
@keyframes startup-loading-slide {
  from {
    transform: translateX(-100%);
  }
  to {
    transform: translateX(250%);
  }
}
@keyframes startup-loading-give-up {
  to {
    opacity: 0;
    visibility: hidden;
  }
}
@media (prefers-reduced-motion: reduce) {
  .startup-loading-bar::after {
    animation-duration: 3s;
  }
}
`;

/**
 * A full screen logo and loading bar over the first page an app shell
 * loads, taken away once that page is fully there. The shells enter through
 * the frontdoor redirect pages, which show the same screen, so the bar stays
 * up from the shell's own loading page until the app can be used, rather than
 * the page showing half drawn.
 *
 * It is in the server's HTML, so it is up from the first paint. It goes once
 * React has hydrated the page (effects only run after that) and the window's
 * "load" event has fired, so styles, fonts and images are in too.
 */
export function StartupLoadingScreen() {
  const [state, setState] = useState<"showing" | "hiding" | "gone">("showing");

  useEffect(() => {
    let timer: ReturnType<typeof setTimeout> | undefined = undefined;

    function hide() {
      setState("hiding");
      timer = setTimeout(() => setState("gone"), FADE_OUT_MS);
    }

    if (document.readyState === "complete") {
      hide();
    } else {
      window.addEventListener("load", hide, { once: true });
    }

    return () => {
      window.removeEventListener("load", hide);
      clearTimeout(timer);
    };
  }, []);

  if (state === "gone") {
    return null;
  }

  return (
    <div
      className="startup-loading"
      role="progressbar"
      aria-label="Loading"
      style={
        state === "hiding" ? { opacity: 0, pointerEvents: "none" } : undefined
      }
    >
      <style dangerouslySetInnerHTML={{ __html: CSS }} />
      <img src="/logo.png" alt="" />
      <div className="startup-loading-bar" />
    </div>
  );
}

import { useEffect, useState } from "react";

import { STARTUP_LOADING_LOGO_DATA_URI } from "#/core/infra/component/startup-loading-logo";
import { strataPalettes } from "#/core/infra/component/strata-tokens";

const ID = "startup-loading";
// How long the screen takes to fade out once the page is ready.
const FADE_OUT_MS = 200;
// If the page never says it is ready (its scripts failed to load, say), the
// screen goes away on its own after this long, so it can't hide a page that
// is there for good.
const GIVE_UP_AFTER_S = 20;
// One pass of the bar, and its slower one for reduced motion. Keep them, and
// the phase script, the same as the frontdoor-redirect-hack pages'.
const SLIDE_MS = 1100;
const SLIDE_REDUCED_MS = 3000;

// Whether the screen has been up and gone. It only covers the first page the
// server renders: a later mount (the person leaves the app's routes and comes
// back) has nothing to wait for.
let done = false;

// In a style element rather than MUI's sx, because the server renders it and
// it must look right before any script runs. It is the screen of the
// frontdoor-redirect-hack pages, which come just before it, so it has their
// colors: the device's scheme, not the one the person picked in the app, which
// the pages before can't know. The app shows in that one once this goes.
const CSS = `
#${ID} {
  --startup-loading-ground: ${strataPalettes.dark.ground};
  --startup-loading-accent: ${strataPalettes.dark.amber};
  --startup-loading-track: ${strataPalettes.dark.amberTint};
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
  background-color: var(--startup-loading-ground);
  animation: startup-loading-give-up ${FADE_OUT_MS}ms ease-out
    ${GIVE_UP_AFTER_S}s forwards;
}
@media (prefers-color-scheme: light) {
  #${ID} {
    --startup-loading-ground: ${strataPalettes.light.ground};
    --startup-loading-accent: ${strataPalettes.light.amber};
    --startup-loading-track: ${strataPalettes.light.amberTint};
  }
}
#${ID}.startup-loading-done {
  opacity: 0;
  visibility: hidden;
  pointer-events: none;
  transition: opacity ${FADE_OUT_MS}ms ease-out, visibility 0s linear ${FADE_OUT_MS}ms;
}
#${ID} img {
  width: 56px;
  height: 56px;
}
#${ID} .startup-loading-bar {
  position: relative;
  width: 120px;
  height: 3px;
  border-radius: 2px;
  overflow: hidden;
  background-color: var(--startup-loading-track);
}
#${ID} .startup-loading-bar::after {
  content: "";
  position: absolute;
  top: 0;
  bottom: 0;
  left: 0;
  width: 40%;
  border-radius: 2px;
  background-color: var(--startup-loading-accent);
  animation: startup-loading-slide ${SLIDE_MS}ms ease-in-out infinite;
  animation-delay: var(--startup-loading-phase, 0ms);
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
  #${ID} .startup-loading-bar::after {
    animation-duration: ${SLIDE_REDUCED_MS}ms;
  }
}
`;

// Starts the bar where the wall clock says it is, rather than at the left.
// The frontdoor-redirect-hack pages do the same, so the bar carries on
// across the change of page instead of jumping back. Runs as the server's HTML
// is read, before the first paint.
const PHASE_SCRIPT = `(function(){
  var screen = document.getElementById("${ID}");
  if (!screen) { return; }
  var period = window.matchMedia("(prefers-reduced-motion: reduce)").matches ? ${SLIDE_REDUCED_MS} : ${SLIDE_MS};
  screen.style.setProperty("--startup-loading-phase", -(Date.now() % period) + "ms");
})();`;

/**
 * A full screen logo and loading bar over the first page an app shell
 * loads, taken away once that page is fully there. The shells enter through
 * the frontdoor redirect pages, which show the same screen, so the bar stays
 * up from the shell's own loading page until the app can be used, rather than
 * the page showing half drawn.
 *
 * It is plain HTML, CSS and a script in the server's page, ahead of the page
 * itself, so it is the first thing drawn, and is drawn the same as the
 * redirect page before it: same colors, logo inline, bar where that one's was.
 * React only takes it away: once it has hydrated the page (effects only run
 * after that) and the window's "load" event has fired, so styles, fonts and
 * images are in too. It does so on the element itself, so nothing about it
 * changes as React renders.
 */
export function StartupLoadingScreen() {
  // Fixed at mount, so a render while it fades doesn't cut that short.
  const [show] = useState(() => !done);

  useEffect(() => {
    if (!show) {
      return;
    }

    const screen = document.getElementById(ID);
    if (screen === null) {
      return;
    }

    function hide() {
      done = true;
      screen?.classList.add("startup-loading-done");
    }

    if (document.readyState === "complete") {
      hide();
      return;
    }

    window.addEventListener("load", hide, { once: true });
    return () => window.removeEventListener("load", hide);
  }, [show]);

  if (!show) {
    return null;
  }

  return (
    <>
      <style dangerouslySetInnerHTML={{ __html: CSS }} />
      {/* The phase script sets a style on it before React hydrates. */}
      <div
        id={ID}
        role="progressbar"
        aria-label="Loading"
        suppressHydrationWarning
      >
        <img src={STARTUP_LOADING_LOGO_DATA_URI} alt="" />
        <div className="startup-loading-bar" />
      </div>
      <script dangerouslySetInnerHTML={{ __html: PHASE_SCRIPT }} />
    </>
  );
}

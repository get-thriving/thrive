import { useEffect } from "react";
import { useNavigate } from "react-router";

/**
 * Goes to the page a notification is about, once it is clicked and the service
 * worker picks this tab for it (ADR 0032). It shows nothing.
 */
export function NotificationOpener() {
  const navigate = useNavigate();

  useEffect(() => {
    // A browser has none on a page that is not over https.
    if (!("serviceWorker" in navigator)) {
      return;
    }
    const { serviceWorker } = navigator;

    function openPage({ data }: MessageEvent) {
      if (data?.type !== "open-page") {
        return;
      }
      // Ours for sure, as the service worker made it so.
      const url = new URL(data.path, window.location.origin);
      // What may be half written on that very page stays.
      if (url.pathname !== window.location.pathname) {
        void navigate(url.pathname + url.search);
      }
    }

    serviceWorker.addEventListener("message", openPage);
    return () => serviceWorker.removeEventListener("message", openPage);
  }, [navigate]);

  return null;
}

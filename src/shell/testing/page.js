// Opens one of the shell's pages in a test: its own HTML, then what its script
// does once the page has loaded, and waits until that is done.
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

import { vi } from "vitest";

const PAGES = resolve(import.meta.dirname, "..", "pages");

const SCRIPTS = {
  index: () => import("../pages/index.js"),
  error: () => import("../pages/error.js"),
  "pick-server": () => import("../pages/pick-server.js"),
};

// What each page's script does on load. A script runs once, as a module does,
// so what it would do is kept, to do again on each page a test opens.
const onLoad = {};

/** Puts the location the page is at, so a test can see where it sends one. */
export function stubLocation(search = "") {
  const location = {
    search,
    href: "",
    replace: vi.fn(),
  };
  vi.stubGlobal("location", location);
  return location;
}

async function onLoadOf(name) {
  if (onLoad[name] === undefined) {
    const listen = document.addEventListener.bind(document);
    const spy = vi
      .spyOn(document, "addEventListener")
      .mockImplementation((type, listener, options) => {
        if (type === "DOMContentLoaded") {
          onLoad[name] = listener;
        } else {
          listen(type, listener, options);
        }
      });
    await SCRIPTS[name]();
    spy.mockRestore();
  }
  return onLoad[name];
}

export async function openPage(name) {
  const html = readFileSync(resolve(PAGES, `${name}.html`), "utf8");
  document.body.innerHTML = html
    .slice(html.indexOf("<body>") + "<body>".length, html.indexOf("</body>"))
    .replaceAll("{{title}}", "Thrive")
    .replace(/\{\{[#/][^}]*\}\}/gu, "")
    .replace(/<script[\s\S]*?<\/script>/gu, "");

  await (
    await onLoadOf(name)
  )();
}

/** Lets what a click started run to its end. Timers, faked or not, are left alone. */
export async function settled() {
  for (let i = 0; i < 20; i++) {
    await Promise.resolve();
  }
}

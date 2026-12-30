# Thrive Shell

The local pages and server logic shared by the desktop (Electron) and mobile
(Capacitor) apps:

- `pages/`: the loading, error and server picker pages, with their scripts
  and `shell.css`. They reach the platform only through an adapter, which each
  app's build aliases as `#adapter` (see `pages/shell.js`).
- `lib/check-server.js`: checks that an address is a compatible Thrive server.
  The desktop main process and the mobile adapter both use it.
- `lib/device-id.js`: the id each app gives a server for the device it runs on
  (ADR 0031).
- `lib/telemetry.js`: when and what the apps report to Sentry, and how it is
  scrubbed (ADR 0026). Each app brings its own SDK and hands it in.
- `vite.js`: `shellViteConfig`, which each app's `vite.config.ts` calls to
  build the pages into its own `dist`.

const { FusesPlugin } = require("@electron-forge/plugin-fuses");
const { FuseV1Options, FuseVersion } = require("@electron/fuses");
const fs = require("fs").promises;
const path = require("path");

const { copyRuntimeModules } = require("./forge/runtime-modules.js");

require("dotenv").config({
  path: ["Config.project", "../Config.global", "../../secrets/Config.secrets"],
});

module.exports = {
  outDir: `../../.build-cache/desktop/${process.env.DISTRIBUTION}/v${process.env.VERSION}`,
  packagerConfig: {
    name: process.env.PUBLIC_NAME,
    appBundleId: process.env.BUNDLE_ID,
    appCategoryType: "public.app-category.productivity",
    appCopyright: process.env.COPYRIGHT,
    appVersion: process.env.VERSION,
    buildVersion: process.env.VERSION,
    asar: true,
    icon: "assets/jupiter.icns",
    overwrite: true,
    platform: ["darwin", "mas"],
    extraResource: ["README.md", "LICENSE"],
    derefSymlinks: true,
    prune: false,
    // What the app needs of node_modules is put there by the hook below.
    ignore: [/^\/node_modules($|\/)/, /^\/forge($|\/|\.)/, /\.(test\.js|bak)$/],
  },
  rebuildConfig: {},
  hooks: {
    packageAfterCopy: async (config, buildPath) => {
      copyRuntimeModules(__dirname, buildPath);

      // The app reads which of the two it is from here.
      const projectPath = path.join(buildPath, "Config.project");
      const project = await fs.readFile(projectPath, "utf8");
      await fs.writeFile(
        projectPath,
        project.replace(
          /^DISTRIBUTION=.*$/m,
          `DISTRIBUTION=${process.env.DISTRIBUTION}`,
        ),
      );
    },
  },
  plugins: [
    {
      name: "@electron-forge/plugin-auto-unpack-natives",
      config: {},
    },
    new FusesPlugin({
      version: FuseVersion.V1,
      [FuseV1Options.RunAsNode]: false,
      [FuseV1Options.EnableCookieEncryption]: true,
      [FuseV1Options.EnableNodeOptionsEnvironmentVariable]: false,
      [FuseV1Options.EnableNodeCliInspectArguments]: false,
      [FuseV1Options.EnableEmbeddedAsarIntegrityValidation]: true,
      [FuseV1Options.OnlyLoadAppFromAsar]: true,
    }),
  ],
};

// Says what is missing to sign the Mac apps, and fails if anything is. Run from
// src/desktop, as `mise run build:desktop` does before it builds.

import { config } from "dotenv";

import { findSigningProblems } from "./signing.js";

config({
  path: ["../Config.global", "../../secrets/Config.secrets"],
  quiet: true,
});

const problems = findSigningProblems(process.env);
for (const problem of problems) {
  console.error(`- ${problem}`);
}
process.exitCode = problems.length > 0 ? 1 : 0;

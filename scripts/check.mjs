// One command for the checks: backend tests and frontend type check.
import { spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { apiDir, webDir, venvPython, isWindows } from "./lib.mjs";

if (!existsSync(venvPython)) {
  console.error("[check] backend virtualenv not found. See the setup steps in README.");
  process.exit(1);
}

const steps = [
  { name: "backend tests", cmd: venvPython, args: ["-m", "pytest", "-q"], cwd: apiDir, shell: false },
  { name: "frontend types", cmd: "npx", args: ["tsc", "--noEmit"], cwd: webDir, shell: isWindows },
];

let failed = 0;
for (const step of steps) {
  console.log(`\n[check] ${step.name}`);
  const result = spawnSync(step.cmd, step.args, { cwd: step.cwd, stdio: "inherit", shell: step.shell });
  if (result.status !== 0) {
    failed += 1;
    console.error(`[check] ${step.name}: FAILED`);
  } else {
    console.log(`[check] ${step.name}: ok`);
  }
}
if (failed) {
  console.error("\n[check] If the backend tests failed on connection, PostgreSQL is not running.");
  console.error("[check] Start it with: docker compose -f infrastructure/docker/docker-compose.yml up -d\n");
}
process.exit(failed ? 1 : 0);

// Starts the backend, waits until it reports healthy, then starts the frontend.
// Why not a fixed delay: the API may take longer than any guessed number of seconds.
import { spawn, spawnSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { apiDir, webDir, venvPython, isWindows, readEnvFile, root, prefixed } from "./lib.mjs";

const API_HEALTH = "http://localhost:8000/health";
const HEALTH_TIMEOUT_MS = 60_000;
const MIN_PYTHON = [3, 10];

function fail(message) {
  console.error(`\n[dev] ${message}\n`);
  process.exit(1);
}

// 1. Prerequisites with clear messages
if (!existsSync(venvPython)) {
  fail("Backend virtualenv not found. Create it first:\n" +
    "  cd services/api && python3.12 -m venv .venv && pip install -r requirements.txt && pip install -e ../agents");
}
if (!existsSync(join(webDir, "node_modules"))) {
  fail("Frontend dependencies not found. Run: cd apps/web && npm install");
}
const version = spawnSync(venvPython, ["-c", "import sys; print(*sys.version_info[:2])"], { encoding: "utf8" });
const [major, minor] = (version.stdout ?? "0 0").trim().split(" ").map(Number);
if (major < MIN_PYTHON[0] || (major === MIN_PYTHON[0] && minor < MIN_PYTHON[1])) {
  fail(`Backend venv uses Python ${major}.${minor}; need 3.10+. Recreate .venv with python3.12.`);
}

const children = [];
function stopAll() {
  for (const child of children) if (!child.killed) child.kill();
}
process.on("SIGINT", () => { stopAll(); process.exit(0); });
process.on("SIGTERM", () => { stopAll(); process.exit(0); });

// 2. Backend
console.log("[dev] starting backend on http://localhost:8000");
const api = spawn(venvPython, ["-m", "uvicorn", "app.main:app", "--reload", "--port", "8000"],
  { cwd: apiDir, env: { ...process.env, ...readEnvFile(join(root, ".env")) } });
children.push(api);
prefixed("api", api.stdout);
prefixed("api", api.stderr);
api.on("exit", (code) => { if (code) { stopAll(); fail(`backend exited with code ${code}`); } });

// 3. Wait for health
async function waitForHealth() {
  const deadline = Date.now() + HEALTH_TIMEOUT_MS;
  while (Date.now() < deadline) {
    try {
      const res = await fetch(API_HEALTH);
      if (res.ok) return true;
    } catch { /* not listening yet */ }
    await new Promise((r) => setTimeout(r, 500));
  }
  return false;
}

const healthy = await waitForHealth();
if (!healthy) {
  stopAll();
  fail(`backend did not become healthy at ${API_HEALTH} within 60 s. Read the [api] lines above; if they mention the database, start it: docker compose -f infrastructure/docker/docker-compose.yml up -d`);
}
console.log("[dev] backend is healthy, starting frontend on http://localhost:3000");

// 4. Frontend. Only NEXT_PUBLIC_* values reach the browser bundle.
const env = readEnvFile(join(root, ".env"));
const publicEnv = Object.fromEntries(Object.entries(env).filter(([k]) => k.startsWith("NEXT_PUBLIC_")));
const web = spawn("npm", ["run", "dev"], {
  cwd: webDir,
  env: { ...process.env, ...publicEnv },
  shell: isWindows,
});
children.push(web);
prefixed("web", web.stdout);
prefixed("web", web.stderr);
web.on("exit", (code) => { stopAll(); process.exit(code ?? 0); });

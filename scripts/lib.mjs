import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export const root = join(dirname(fileURLToPath(import.meta.url)), "..");
export const isWindows = process.platform === "win32";
export const apiDir = join(root, "services", "api");
export const webDir = join(root, "apps", "web");

export const venvPython = isWindows
  ? join(apiDir, ".venv", "Scripts", "python.exe")
  : join(apiDir, ".venv", "bin", "python");

/** Minimal .env reader: KEY=VALUE lines, comments and blank lines ignored. No dependencies. */
export function readEnvFile(path) {
  if (!existsSync(path)) return {};
  const out = {};
  for (const raw of readFileSync(path, "utf8").split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith("#") || !line.includes("=")) continue;
    const [key, ...rest] = line.split("=");
    out[key.trim()] = rest.join("=").trim().replace(/^["']|["']$/g, "");
  }
  return out;
}

/** Prefix every output line so the two services are easy to tell apart in one terminal. */
export function prefixed(label, stream) {
  let buffer = "";
  stream.on("data", (chunk) => {
    buffer += chunk.toString();
    const lines = buffer.split(/\r?\n/);
    buffer = lines.pop() ?? "";
    for (const line of lines) if (line.trim()) console.log(`[${label}] ${line}`);
  });
}

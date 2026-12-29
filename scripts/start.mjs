#!/usr/bin/env node
// `npm start`: run the app without Docker.
//
// 1. Finds Python 3.10+, creates backend/.venv and installs the backend packages (only when they changed).
// 2. Installs the frontend packages (only when package-lock.json changed).
// 3. Starts the API on :8000, waits for it, then starts the Vite dev server on :5173.
//
// `npm test` runs the same setup, then the backend tests.
// Uses only Node built-ins so it works straight after cloning.

import { spawn, spawnSync } from "node:child_process";
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const BACKEND = join(ROOT, "backend");
const FRONTEND = join(ROOT, "frontend");
const VENV = join(BACKEND, ".venv");
const IS_WIN = process.platform === "win32";
const VENV_PY = IS_WIN ? join(VENV, "Scripts", "python.exe") : join(VENV, "bin", "python");
const NPM = IS_WIN ? "npm.cmd" : "npm";
const API_PORT = process.env.API_PORT ?? "8000";
const WEB_PORT = process.env.WEB_PORT ?? "5173";
const testMode = process.argv.includes("--test");

const log = (msg) => console.log(`\x1b[36m[setup]\x1b[0m ${msg}`);
const fail = (msg) => {
  console.error(`\x1b[31m[setup] ${msg}\x1b[0m`);
  process.exit(1);
};

function run(cmd, args, opts = {}) {
  const r = spawnSync(cmd, args, { stdio: "inherit", shell: IS_WIN, ...opts });
  if (r.status !== 0) fail(`Command failed: ${cmd} ${args.join(" ")}`);
}

function hashOf(...files) {
  const h = createHash("sha256");
  for (const f of files) h.update(existsSync(f) ? readFileSync(f) : "");
  return h.digest("hex");
}

function findPython() {
  const candidates = IS_WIN
    ? [["py", ["-3"]], ["python", []]]
    : [["python3.12", []], ["python3.13", []], ["python3", []], ["python", []]];
  for (const [cmd, pre] of candidates) {
    const r = spawnSync(cmd, [...pre, "-c", "import sys; print(sys.version_info[0], sys.version_info[1])"], {
      encoding: "utf8",
      shell: IS_WIN,
    });
    if (r.status === 0) {
      const [major, minor] = r.stdout.trim().split(" ").map(Number);
      if (major === 3 && minor >= 10) return [cmd, pre];
    }
  }
  fail("Python 3.10 or newer is needed for `npm start` (or use `docker compose up`).");
}

function setupBackend() {
  if (!existsSync(VENV_PY)) {
    const [py, pre] = findPython();
    log(`Creating Python environment in backend/.venv (${py})`);
    run(py, [...pre, "-m", "venv", VENV]);
  }
  const reqs = [join(BACKEND, "requirements.txt"), join(BACKEND, "requirements-dev.txt")];
  const marker = join(VENV, ".requirements-hash");
  const want = hashOf(...reqs);
  if (!existsSync(marker) || readFileSync(marker, "utf8") !== want) {
    log("Installing backend packages");
    run(VENV_PY, ["-m", "pip", "install", "--disable-pip-version-check", "-q", "-r", reqs[1]]);
    writeFileSync(marker, want);
  }
}

function setupFrontend() {
  const lock = join(FRONTEND, "package-lock.json");
  const marker = join(FRONTEND, "node_modules", ".lock-hash");
  const want = hashOf(lock);
  if (!existsSync(marker) || readFileSync(marker, "utf8") !== want) {
    log("Installing frontend packages");
    run(NPM, ["ci", "--no-audit", "--no-fund"], { cwd: FRONTEND });
    writeFileSync(marker, want);
  }
}

// --- run both servers --------------------------------------------------------

const children = [];

function start(name, color, cmd, args, cwd) {
  const child = spawn(cmd, args, { cwd, shell: IS_WIN, env: process.env });
  const prefix = `\x1b[${color}m[${name}]\x1b[0m `;
  const pipe = (stream, out) => {
    let buf = "";
    stream.on("data", (chunk) => {
      buf += chunk;
      const lines = buf.split("\n");
      buf = lines.pop();
      for (const line of lines) out.write(prefix + line + "\n");
    });
  };
  pipe(child.stdout, process.stdout);
  pipe(child.stderr, process.stderr);
  child.on("exit", (code) => {
    console.log(`${prefix}stopped (${code ?? "signal"})`);
    shutdown(code ?? 0);
  });
  children.push(child);
  return child;
}

let shuttingDown = false;
function shutdown(code) {
  if (shuttingDown) return;
  shuttingDown = true;
  for (const c of children) if (c.exitCode === null) c.kill();
  setTimeout(() => process.exit(code), 300);
}
process.on("SIGINT", () => shutdown(0));
process.on("SIGTERM", () => shutdown(0));

async function waitForApi(timeoutMs = 60_000) {
  const url = `http://127.0.0.1:${API_PORT}/api/health`;
  const until = Date.now() + timeoutMs;
  while (Date.now() < until) {
    try {
      if ((await fetch(url)).ok) return;
    } catch {
      /* not up yet */
    }
    await new Promise((r) => setTimeout(r, 400));
  }
  fail(`API did not start on port ${API_PORT}`);
}

// --- main --------------------------------------------------------------------

setupBackend();

if (testMode) {
  run(VENV_PY, ["-m", "pytest", "-q"], { cwd: BACKEND });
  process.exit(0);
}

setupFrontend();

start("api", "33", VENV_PY, ["-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", API_PORT], BACKEND);
await waitForApi();
start("web", "35", NPM, ["run", "dev", "--", "--port", WEB_PORT, "--strictPort"], FRONTEND);
log(`App running: open http://localhost:${WEB_PORT}  (API docs: http://localhost:${API_PORT}/docs)  ·  Ctrl+C to stop`);

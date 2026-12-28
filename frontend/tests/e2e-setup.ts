import { execFileSync, spawn, type ChildProcess } from "node:child_process";
import { randomUUID } from "node:crypto";
import { existsSync } from "node:fs";
import { createServer } from "node:net";
import path from "node:path";
import { setTimeout as delay } from "node:timers/promises";

/** Launch only resources owned by this test run; never touch the development database. */
export default async function setup() {
  const root = path.resolve("..");
  const localPython = path.join(root, ".venv", "bin", "python");
  const python = existsSync(localPython) ? localPython : "python3";
  const token = randomUUID();
  let container = "";
  let api: ChildProcess | undefined;
  let vite: ChildProcess | undefined;
  let cleaned = false;

  const clean = () => {
    if (cleaned) return;
    cleaned = true;
    vite?.kill("SIGTERM");
    api?.kill("SIGTERM");
    if (container) {
      try {
        execFileSync("docker", ["rm", "-f", container], { stdio: "ignore" });
      } catch {
        /* Already removed. */
      }
    }
  };
  process.once("exit", clean);
  try {
    container = execFileSync(
      "docker",
      [
        "run",
        "--rm",
        "-d",
        "--label",
        `clinicops-ai.test-run=${token}`,
        "-e",
        "POSTGRES_USER=clinicops_test",
        "-e",
        "POSTGRES_PASSWORD=isolated_test_only",
        "-e",
        "POSTGRES_DB=clinicops_test",
        "-p",
        "127.0.0.1::5432",
        "postgres:17-alpine",
      ],
      { encoding: "utf8" },
    ).trim();
    let ready = false;
    for (let i = 0; i < 120; i++) {
      try {
        execFileSync(
          "docker",
          [
            "exec",
            container,
            "pg_isready",
            "-U",
            "clinicops_test",
            "-d",
            "clinicops_test",
          ],
          { stdio: "ignore" },
        );
        ready = true;
        break;
      } catch {
        await delay(250);
      }
    }
    if (!ready) throw new Error("Isolated PostgreSQL did not start");
    const binding = execFileSync("docker", ["port", container, "5432/tcp"], {
      encoding: "utf8",
    })
      .trim()
      .split("\n")[0];
    const pgPort = binding.split(":").at(-1);
    const databaseUrl = `postgresql://clinicops_test:isolated_test_only@127.0.0.1:${pgPort}/clinicops_test`;
    const env = { ...process.env, CLINICOPS_DATABASE_URL: databaseUrl };
    execFileSync(python, ["-m", "alembic", "upgrade", "head"], {
      cwd: root,
      env,
      stdio: "pipe",
    });
    const listener = createServer();
    await new Promise<void>((resolve) =>
      listener.listen(0, "127.0.0.1", resolve),
    );
    const port = (listener.address() as import("node:net").AddressInfo).port;
    await new Promise<void>((resolve, reject) =>
      listener.close((error) => (error ? reject(error) : resolve())),
    );
    api = spawn(
      python,
      [
        "-m",
        "uvicorn",
        "clinicops.api:app",
        "--host",
        "127.0.0.1",
        "--port",
        String(port),
      ],
      { cwd: root, env, stdio: "ignore" },
    );
    const health = `http://127.0.0.1:${port}/api/v1/health`;
    let apiReady = false;
    for (let i = 0; i < 120; i++) {
      try {
        if ((await fetch(health)).ok) {
          apiReady = true;
          break;
        }
      } catch {
        /* Starting. */
      }
      if (api.exitCode !== null) break;
      await delay(250);
    }
    if (!apiReady) throw new Error("Isolated API did not start");
    const frontendGuard = createServer();
    await new Promise<void>((resolve, reject) => {
      frontendGuard.once("error", reject);
      frontendGuard.listen(15173, "127.0.0.1", resolve);
    });
    await new Promise<void>((resolve, reject) =>
      frontendGuard.close((error) => (error ? reject(error) : resolve())),
    );
    vite = spawn(
      path.resolve("node_modules/.bin/vite"),
      [
        "--host",
        "127.0.0.1",
        "--port",
        "15173",
        "--strictPort",
        "--bypass-lock",
      ],
      {
        env: {
          ...process.env,
          CLINICOPS_PROXY_TARGET: `http://127.0.0.1:${port}`,
        },
        stdio: "ignore",
      },
    );
    let frontendReady = false;
    for (let i = 0; i < 120; i++) {
      try {
        if ((await fetch("http://127.0.0.1:15173/")).ok) {
          frontendReady = true;
          break;
        }
      } catch {
        /* Starting. */
      }
      if (vite.exitCode !== null) break;
      await delay(250);
    }
    if (!frontendReady) throw new Error("Isolated frontend did not start");
    return async () => {
      clean();
      const waitForExit = (child?: ChildProcess) =>
        new Promise<void>((resolve) => {
          if (!child || child.exitCode !== null || child.signalCode !== null) {
            resolve();
            return;
          }
          const timer = setTimeout(() => {
            child.kill("SIGKILL");
            resolve();
          }, 3000);
          child.once("exit", () => {
            clearTimeout(timer);
            resolve();
          });
        });
      await Promise.all([waitForExit(vite), waitForExit(api)]);
      process.removeListener("exit", clean);
    };
  } catch (error) {
    clean();
    process.removeListener("exit", clean);
    throw error;
  }
}

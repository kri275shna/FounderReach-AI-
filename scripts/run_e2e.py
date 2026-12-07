"""Start seeded backend + Next.js server, run Playwright E2E tests, and clean up."""

import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
NODE_DIR = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "nodejs"


def wait_for_http(url: str, timeout_s: int = 30) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.5)
    raise TimeoutError(f"Timed out waiting for {url}")


def main() -> int:
    env = os.environ.copy()
    if NODE_DIR.exists():
        env["PATH"] = f"{NODE_DIR};{env.get('PATH', '')}"

    db_file = BACKEND_DIR / "e2e_test.db"
    if db_file.exists():
        db_file.unlink()

    env["DATABASE_URL"] = "sqlite:///./e2e_test.db"
    env["CORS_ORIGINS"] = "http://localhost:3000,http://127.0.0.1:3000"
    env["OLLAMA_ENABLED"] = "false"
    env["SMTP_ENABLED"] = "false"

    py_exe = str(BACKEND_DIR / ".venv" / "Scripts" / "python.exe")
    npx_cmd = str(NODE_DIR / "npx.cmd") if (NODE_DIR / "npx.cmd").exists() else "npx"

    print("1. Bootstrapping & seeding E2E database...")
    subprocess.run([py_exe, "-m", "app.data.bootstrap_e2e"], cwd=BACKEND_DIR, env=env, check=True)

    print("2. Starting FastAPI backend on :8000...")
    backend_proc = subprocess.Popen(
        [py_exe, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=BACKEND_DIR,
        env=env,
    )
    frontend_proc = None
    try:
        wait_for_http("http://127.0.0.1:8000/api/v1/health")

        print("3. Starting Next.js frontend on :3000...")
        frontend_proc = subprocess.Popen(
            [npx_cmd, "next", "start", "-H", "localhost", "-p", "3000"],
            cwd=FRONTEND_DIR,
            env=env,
        )
        wait_for_http("http://localhost:3000/")

        print("4. Running Playwright E2E tests...")
        e2e_env = env.copy()
        e2e_env["E2E_BASE_URL"] = "http://localhost:3000"
        res = subprocess.run(
            [npx_cmd, "playwright", "test"],
            cwd=FRONTEND_DIR,
            env=e2e_env,
        )
        return res.returncode
    finally:
        if frontend_proc is not None:
            frontend_proc.terminate()
            frontend_proc.wait(timeout=5)
        backend_proc.terminate()
        backend_proc.wait(timeout=5)
        if db_file.exists():
            try:
                db_file.unlink()
            except OSError:
                pass


if __name__ == "__main__":
    raise SystemExit(main())

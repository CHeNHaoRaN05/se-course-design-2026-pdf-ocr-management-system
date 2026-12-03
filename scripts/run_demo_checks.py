"""Start the two local demo environments and optionally run the documented checks."""
import argparse
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path
from urllib.request import ProxyHandler, build_opener

ROOT = Path(__file__).resolve().parents[1]
SYSTEM = ROOT / "pdf_system"
FRONT = SYSTEM / "frontend"
LOCAL = "http://127.0.0.1:"


def stop(process):
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


def start(stack, args, cwd, env, url, logfile):
    log = stack.enter_context(logfile.open("wb"))
    process = subprocess.Popen(args, cwd=cwd, env=env, stdout=log, stderr=log)
    stack.callback(stop, process)
    client = build_opener(ProxyHandler({}))
    for _ in range(100):
        if process.poll() is not None:
            break
        try:
            with client.open(url, timeout=1) as response:
                return response.read()
        except OSError:
            time.sleep(0.3)
    raise RuntimeError(f"Service unavailable: {url}. See {logfile}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manual", action="store_true", help="keep services open for the presenters")
    parser.add_argument("--backend-python", default=str(SYSTEM / ".venv/Scripts/python.exe"))
    parser.add_argument("--prepare-python", default=sys.executable)
    opts = parser.parse_args()
    node = shutil.which("node")
    if not node:
        parser.error("Install Node.js and add node to PATH.")
    py = opts.backend_python
    vite = FRONT / "node_modules/vite/bin/vite.js"
    if not vite.is_file():
        parser.error("Install frontend dependencies with npm ci in pdf_system/frontend.")
    ports = (8000, 8001, 5173, 5174) if opts.manual else (18640, 18641, 18650, 18651)
    for port in ports:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", port))
    out = Path(tempfile.mkdtemp(prefix="se-demo-"))
    print(f"Session directory: {out}", flush=True)
    env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8",
               PDF_DATABASE_URL="sqlite:///" + (out / "demo.db").as_posix(),
               PDF_STORAGE_DIR=str(out / "storage"), PDF_OCR_STORAGE=str(out / "storage"),
               PDF_JWT_SECRET=secrets.token_hex(32), PDF_OCR_ENABLED="true",
               PDF_OCR_PACKAGE_DIR=str(ROOT / "pdf_ocr_module"), NO_PROXY="127.0.0.1,localhost")
    apis = [LOCAL + str(port) for port in ports[:2]]
    pages = [LOCAL + str(port) for port in ports[2:]]
    with ExitStack() as stack:
        subprocess.run([py, "-m", "backend.scripts.init_db"], cwd=SYSTEM, env=env, check=True)
        for i, port in enumerate(ports[:2]):
            mounted = i == 0
            health = start(stack, [py, "-m", "uvicorn", "backend.main:create_app", "--factory",
                                   "--host", "127.0.0.1", "--port", str(port)], SYSTEM,
                           dict(env, PDF_OCR_ENABLED=str(mounted).lower()),
                           apis[i] + "/health", out / f"api-{port}.log")
            if json.loads(health)["ocr_mounted"] != mounted:
                raise RuntimeError(f"Unexpected OCR mount state. See {out}/api-{port}.log")
        subprocess.run([opts.prepare_python, "-m", "backend.scripts.prepare_demo", "--seed",
                        "--seed-index", "--api", apis[0], "--out", str(out / "sample")],
                       cwd=SYSTEM, env=env, check=True)
        for i, port in enumerate(ports[2:]):
            start(stack, [node, str(vite), "--host", "127.0.0.1", "--strictPort", "--port", str(port)],
                  FRONT, dict(env, SE_API_TARGET=apis[i]), pages[i], out / f"vite-{port}.log")
        if opts.manual:
            print(f"Normal: {pages[0]} / {apis[0]}/docs\nDegraded: {pages[1]} / {apis[1]}/docs")
            input("Keep this terminal open. Press Enter after all presentations to stop. ")
            return
        results = out / "results.json"
        subprocess.run([py, str(ROOT / "scripts/verify_test_cases.py"), apis[0], str(results),
                        str(ROOT / "test_materials/demo"), str(out / "demo.db"), str(out / "storage"),
                        apis[1]], cwd=ROOT, env=env, check=True)
        records = json.loads(results.read_text(encoding="utf8"))
        if len({row["id"] for row in records}) != 36 or any(row["result"] != "PASS" for row in records):
            raise RuntimeError(f"Review case failures in {results}")
        for i, mode in enumerate(("full", "degraded")):
            subprocess.run([node, "scripts/verify-demo-ui.mjs", mode, pages[i], apis[i]],
                           cwd=FRONT, env=env, check=True)


if __name__ == "__main__":
    main()

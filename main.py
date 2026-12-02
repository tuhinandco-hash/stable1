
import os
import sys
import subprocess
import shutil
from pathlib import Path

from fastapi import FastAPI

app = FastAPI(title="Stable Diffusion Installer")

BASE = Path(__file__).resolve().parent
WEBUI = BASE / "stable-diffusion-webui"
PORT = os.environ.get("PORT", "8000")

REPOSITORY = (
    "https://github.com/AUTOMATIC1111/stable-diffusion-webui.git"
)

process = None


def execute(command, cwd=None):
    return subprocess.run(
        command,
        cwd=cwd,
        check=True,
        text=True
    )


def install():
    global process

    if not shutil.which("git"):
        raise RuntimeError("Git is not installed.")

    if sys.version_info[:2] != (3, 10):
        raise RuntimeError(
            "Python 3.10 is recommended. Detected: "
            + sys.version.split()[0]
        )

    if not WEBUI.exists():
        execute([
            "git",
            "clone",
            "--depth", "1",
            REPOSITORY,
            str(WEBUI)
        ])

    launcher = WEBUI / "webui.sh"

    if not launcher.exists():
        raise RuntimeError("AUTOMATIC1111 launcher not found.")

    env = os.environ.copy()

    env["COMMANDLINE_ARGS"] = (
        "--use-cpu all "
        "--skip-torch-cuda-test "
        "--no-half "
        "--precision full "
        "--listen "
        "--port " + os.environ.get("WEBUI_PORT", "7860")
    )

    env["TORCH_COMMAND"] = (
        "pip install torch torchvision "
        "--index-url https://download.pytorch.org/whl/cpu"
    )

    process = subprocess.Popen(
        ["bash", str(launcher)],
        cwd=str(WEBUI),
        env=env
    )

    return {
        "status": "starting",
        "pid": process.pid
    }


@app.get("/")
def home():
    return {
        "name": "AUTOMATIC1111 Wasmer Installer",
        "status": "online",
        "repository": REPOSITORY
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/install")
def start_installation():
    try:
        return install()
    except Exception as error:
        return {
            "status": "failed",
            "error": str(error)
        }


@app.get("/installation-status")
def installation_status():
    if process is None:
        return {"status": "not_started"}

    code = process.poll()

    if code is None:
        return {"status": "running"}

    return {
        "status": "stopped",
        "exit_code": code
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=int(PORT)
    )

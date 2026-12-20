"""PYCAST desktop launcher.

Starts the local Django website and opens it in the default browser.
The game is launched only when the user presses PLAY on the website.
"""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

BASE_DIR = Path(__file__).resolve().parent
HOST = "127.0.0.1"
PORT = 8000
URL = f"http://{HOST}:{PORT}/"


def is_port_open(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.5)
        return sock.connect_ex((host, port)) == 0


def wait_for_site(process: subprocess.Popen | None, timeout: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process is not None and process.poll() is not None:
            raise RuntimeError(
                f"Django server stopped unexpectedly (exit code {process.returncode})."
            )
        try:
            with urlopen(URL, timeout=1.5) as response:
                if response.status < 500:
                    return True
        except (URLError, TimeoutError, OSError):
            time.sleep(0.4)
    return False


def main() -> int:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pycastsite.settings")
    server_process = None

    try:
        if not is_port_open(HOST, PORT):
            manage_py = BASE_DIR / "manage.py"
            if not manage_py.is_file():
                raise FileNotFoundError("manage.py was not found in the PYCAST folder.")

            server_process = subprocess.Popen(
                [sys.executable, str(manage_py), "runserver", f"{HOST}:{PORT}", "--noreload"],
                cwd=str(BASE_DIR),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        if not wait_for_site(server_process):
            raise RuntimeError(
                "The PYCAST website did not start. Check that Django is installed "
                "in the active Python environment and that port 8000 is available."
            )

        webbrowser.open(URL)
        print(f"PYCAST website is running at {URL}")
        print("Press Ctrl+C here to stop the local website server.")

        if server_process is None:
            # An existing local server was already running; do not stop it.
            input("Press Enter to close this launcher... ")
        else:
            while server_process.poll() is None:
                time.sleep(0.5)

    except KeyboardInterrupt:
        print("\nClosing PYCAST launcher...")
    except Exception as exc:
        print(f"PYCAST launcher error: {exc}")
        input("Press Enter to close... ")
        return 1
    finally:
        if server_process is not None and server_process.poll() is None:
            server_process.terminate()
            try:
                server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server_process.kill()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

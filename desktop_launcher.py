"""
Desktop Launcher for AutoApply AI Native Windows Application.
Starts the local FastAPI + React UI server in a background thread,
waits for /health, and opens a standalone native desktop window via pywebview.
"""
import os
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys._MEIPASS)
    WORK_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
    WORK_DIR = BASE_DIR

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

os.chdir(WORK_DIR)


def _wait_for_health(host: str, port: int, timeout_sec: float = 20.0) -> bool:
    url = f"http://{host}:{port}/health"
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.25)
    return False


def _start_server(host: str, port: int) -> None:
    from backend.app.main import app
    uvicorn.run(app, host=host, port=port, reload=False, log_level="warning")


def main():
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))

    server_thread = threading.Thread(
        target=_start_server,
        args=(host, port),
        daemon=True,
    )
    server_thread.start()
    _wait_for_health(host, port)

    app_url = f"http://{host}:{port}/landing"
    try:
        import webview
        webview.create_window(
            "AutoApply AI",
            app_url,
            width=1360,
            height=860,
            min_size=(1024, 680),
            background_color="#080B14",
        )
        webview.start()
    except Exception:
        webbrowser.open(app_url)
        server_thread.join()


if __name__ == "__main__":
    main()

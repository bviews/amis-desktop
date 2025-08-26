import multiprocessing
import threading
import time

import uvicorn
import webview

from backend.core.globals import site
from backend.core.settings import settings
from backend.main import app

server_instance = None
server_thread = None


def run_server():
    global server_instance
    config = uvicorn.Config(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info",
        reload=False,
    )
    server_instance = uvicorn.Server(config)
    server_instance.run()


def on_closing():
    if server_instance:
        server_instance.should_exit = True


def start_app():
    global server_thread

    server_thread = threading.Thread(target=run_server)
    server_thread.daemon = True
    server_thread.start()

    time.sleep(1.5)

    admin_url = f"http://{settings.host}:{settings.port}{site.router_path}"
    window = webview.create_window(
        "Amis Desktop",
        admin_url,
        width=1280,
        height=800,
        resizable=True,
    )
    try:
        window.events.closing += on_closing
    except Exception:
        pass

    webview.start(debug=False)

    if server_thread:
        server_thread.join()


if __name__ == "__main__":
    multiprocessing.freeze_support()
    start_app()



"""Start the local web app and open it in the default browser."""

from __future__ import annotations

import threading
import time
import urllib.error
import urllib.request
import webbrowser

from werkzeug.serving import make_server

from web_app import create_app

HOST = "127.0.0.1"
PORT = 8765
URL = f"http://{HOST}:{PORT}"


def wait_until_ready(url: str, timeout: float = 10.0) -> bool:
    """Wait until the local Flask server responds before opening a browser."""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=0.25) as response:
                if response.status == 200:
                    return True
        except (OSError, urllib.error.URLError):
            time.sleep(0.1)
    return False


def main() -> int:
    try:
        server = make_server(HOST, PORT, create_app(), threaded=True)
    except OSError as exc:
        print(f"Не удалось запустить Encryptor на {URL}: {exc}")
        print("Проверьте, не запущено ли уже приложение и свободен ли порт 8765.")
        input("Нажмите Enter для выхода...")
        return 1

    thread = threading.Thread(target=server.serve_forever, name="encryptor-web", daemon=True)
    thread.start()
    try:
        if not wait_until_ready(URL):
            print(f"Сервер не ответил вовремя. Адрес: {URL}")
            return 1
        print(f"Encryptor запущен: {URL}")
        webbrowser.open(URL)
        print("Для остановки закройте это окно или нажмите Ctrl+C.")
        while thread.is_alive():
            thread.join(timeout=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

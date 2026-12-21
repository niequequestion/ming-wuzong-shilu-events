# -*- coding: utf-8 -*-
"""serve_app.py —— 啟動本地網頁服務並自動打開瀏覽器（僅用標準庫）。

用法：python -I pipeline/serve_app.py [端口]     默認端口 8765，被佔用時自動向後嘗試
"""
import sys
import threading
import webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

APP = Path(__file__).resolve().parent.parent / "app"


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, *args):
        pass


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    no_open = "--no-open" in sys.argv
    port = int(args[0]) if args else 8765
    httpd = None
    for p in range(port, port + 20):
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            port = p
            break
        except OSError:
            continue
    if httpd is None:
        print("找不到可用端口")
        sys.exit(1)
    url = f"http://127.0.0.1:{port}/"
    print(f"明武宗實錄研究系統已啟動：{url}")
    print("關閉此窗口即退出。")
    if not no_open:
        threading.Timer(0.8, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

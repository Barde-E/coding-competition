"""Petit serveur web local (bibliothèque standard), utilisé par la démo et par le tournoi."""
from __future__ import annotations

import json
import mimetypes
import os
import socket
import sys
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict, Sequence
from urllib.parse import parse_qs, urlparse

WEB_DIR = Path(__file__).resolve().parent.parent / "web"
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("text/css", ".css")


def serve(routes: Dict[str, Callable[[Dict[str, str]], object]], page: str, port: int,
          open_browser: bool = True, web_dirs: Sequence[Path] = (WEB_DIR,)):
    """Sert les fichiers de `web_dirs` (le premier qui a le fichier) et les routes JSON, sur 127.0.0.1."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, status, body: bytes, ctype: str):
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            url = urlparse(self.path)
            if url.path in routes:
                query = {k: v[-1] for k, v in parse_qs(url.query).items()}
                body = json.dumps(routes[url.path](query), ensure_ascii=False).encode("utf-8")
                return self.send(200, body, "application/json; charset=utf-8")
            name = url.path.lstrip("/") or page
            for folder in web_dirs:
                folder = Path(folder).resolve()
                target = (folder / name).resolve()
                if folder in target.parents and target.is_file():
                    break
            else:
                return self.send(404, b"Not found", "text/plain")
            ctype = mimetypes.guess_type(str(target))[0] or "application/octet-stream"
            self.send(200, target.read_bytes(), ctype + "; charset=utf-8")

    with socket.socket() as s:          # le port demandé, sinon un port libre
        try:
            s.bind(("127.0.0.1", port))
        except OSError:
            port = 0
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.daemon_threads = True
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    if open_browser:
        threading.Timer(0.5, open_quietly, [url + page]).start()
    server.url = url
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def open_quietly(url: str):
    """Ouvre `url` dans le navigateur sans laisser ses messages internes (sandbox, Gtk…)
    s'afficher dans le terminal de l'élève : le navigateur hérite d'un stdout/stderr vers /dev/null."""
    if sys.platform == "win32":
        webbrowser.open(url)
        return
    sys.stdout.flush()
    sys.stderr.flush()
    saved = [os.dup(1), os.dup(2)]
    devnull = os.open(os.devnull, os.O_WRONLY)
    try:
        os.dup2(devnull, 1)
        os.dup2(devnull, 2)
        webbrowser.open(url)
    finally:
        os.dup2(saved[0], 1)
        os.dup2(saved[1], 2)
        for fd in (*saved, devnull):
            os.close(fd)


def wait_forever(server):
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        pass
    finally:
        server.shutdown()

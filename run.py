"""Loopback-only interactive demo with separate synthetic customer, payment and owner actions."""

import argparse
import json
import re
import threading
import webbrowser
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from orderguard import store
from orderguard.agent import handle, snapshot
from orderguard.evidence import dashboard
from orderguard.intent import decide
from orderguard.ollama import MODELS, installed_advisor, needs_advice
from orderguard.trace import trace_installed

ROOT = Path(__file__).resolve().parent
ASSETS = {
    "/": ("index.html", "text/html"),
    "/ui.css": ("ui.css", "text/css"),
    "/ui.js": ("ui.js", "text/javascript"),
}


class Handler(BaseHTTPRequestHandler):
    def send(self, data, status=200, mime="application/json", token=None):
        payload = (
            data
            if isinstance(data, bytes)
            else json.dumps(data, ensure_ascii=False).encode("utf-8")
        )
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        )
        if token:
            self.send_header(
                "Set-Cookie",
                f"ogdemo={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=86400",
            )
        self.end_headers()
        self.wfile.write(payload)

    def local(self):
        host = self.headers.get("Host")
        allowed = {
            f"127.0.0.1:{self.server.server_port}",
            f"localhost:{self.server.server_port}",
        }
        return (
            host in allowed
            and self.headers.get("Origin", f"http://{host}") == f"http://{host}"
        )

    def token(self):
        c = SimpleCookie(self.headers.get("Cookie", ""))
        if "ogdemo" in c and re.fullmatch("[0-9a-f]{32}", c["ogdemo"].value):
            return c["ogdemo"].value
        raise ValueError("Start a demo order first")

    def do_GET(self):
        if not self.local():
            return self.send({"error": "Local browser only"}, 403)
        if self.path in ASSETS:
            name, mime = ASSETS[self.path]
            return self.send((ROOT / "static" / name).read_bytes(), mime=mime)
        if self.path == "/api/evaluation":
            return self.send(dashboard())
        if self.path == "/api/state":
            try:
                state = snapshot(self.server.path, self.token())
            except ValueError:
                state = None
            return self.send(
                {
                    "session": state,
                    "traceai": self.server.traceai,
                    "model": self.server.llm,
                }
            )
        return self.send({"error": "Not found"}, 404)

    def do_POST(self):
        if not self.local() or self.headers.get_content_type() != "application/json":
            return self.send({"error": "Use the local JSON client"}, 403)
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 8192:
                raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object")
            path = self.server.path
            if self.path == "/api/new":
                if not isinstance(data.get("item"), str):
                    raise ValueError("Choose a bouquet")
                token = store.create(path, data["item"])
                return self.send(snapshot(path, token), token=token)
            token = self.token()
            order = snapshot(path, token)["order"]
            if str(order["number"]) != str(data.get("number")):
                return self.send({"error": "Order changed. Refresh this tab."}, 409)
            if self.path == "/api/chat":
                s = data.get("text")
                if not isinstance(s, str) or not 1 <= len(s.strip()) <= 500:
                    raise ValueError("Enter 1–500 characters")
                command = {"type": "chat", "text": s.strip()}
            elif self.path == "/api/simulate":
                mode = data.get("mode")
                if mode not in ("valid", "underpay", "currency"):
                    raise ValueError("Invalid simulator event")
                command = {
                    "type": "gateway",
                    "id": "pay-" + mode,
                    "amount": order["amount"] - int(mode == "underpay"),
                    "currency": "USD" if mode == "currency" else "AED",
                }
            elif self.path == "/api/owner":
                if type(data.get("approve")) != bool or not isinstance(
                    data.get("id"), str
                ):
                    raise ValueError("Invalid decision")
                command = {
                    "type": "owner",
                    "review_id": data["id"],
                    "approve": data["approve"],
                }
            else:
                return self.send({"error": "Not found"}, 404)
            command["lang"] = data.get("lang", "en")
            # The desktop skips inference if every possible local model answer
            # would be discarded. Benchmarks still measure every raw proposal.
            advisor = None
            if self.server.llm and command["type"] == "chat":
                if needs_advice(*decide(command["text"], order["number"])):
                    advisor = self.server.llm
            handle(path, token, command, record=self.server.traceai, llm=advisor)
            self.send(snapshot(path, token))
        except (TypeError, ValueError, UnicodeError):
            self.send(
                {"error": "Invalid demo request. Check the order and try again."}, 400
            )

    def log_message(self, *args):
        pass


def server(path, port=8765, tracing=True, llm=None):
    store.initialize(path)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    srv.llm = llm
    srv.path = path
    srv.traceai = tracing and trace_installed()
    return srv


if __name__ == "__main__":
    args = argparse.ArgumentParser()
    args.add_argument("--port", type=int, default=8765)
    args.add_argument("--open", action="store_true")
    args.add_argument("--db", type=Path, default=ROOT / "demo.sqlite")
    args.add_argument("--no-trace", action="store_true")
    args.add_argument(
        "--ollama",
        choices=("auto", *MODELS),
        help="Use an installed local model for constrained intent proposals",
    )
    opts = args.parse_args()
    if opts.ollama == "auto":
        opts.ollama = installed_advisor()
    with server(opts.db, opts.port, not opts.no_trace, opts.ollama) as srv:
        url = f"http://127.0.0.1:{srv.server_port}/"
        print(
            "OrderGuard AI | Synthetic demo |",
            url,
            "| TraceAI",
            srv.traceai,
            "| Intent model",
            opts.ollama or "retrieval",
            flush=True,
        )
        if opts.open:
            threading.Timer(0.45, lambda: webbrowser.open(url)).start()
        try:
            srv.serve_forever()
        except KeyboardInterrupt:
            pass

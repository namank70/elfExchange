"""Run the UI preview locally with Python only; no API keys or packages needed."""
import argparse
import http.client
import json
import os
import socket
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

STATIC = Path(__file__).resolve().parent / "static"
PAGES = {
    "/": (STATIC / "phone.html").read_bytes(),
    "/phone.html": (STATIC / "phone.html").read_bytes(),
    "/screen": (STATIC / "screen.html").read_bytes(),
    "/screen.html": (STATIC / "screen.html").read_bytes(),
}


class PreviewServer(ThreadingHTTPServer):
    allow_reuse_address = os.name != "nt"
    request_queue_size = 32

    def server_bind(self):
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


class FrontendPreview(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"

    def setup(self):
        super().setup()
        self.connection.settimeout(5)

    def reply(self, status, body, content_type="text/html; charset=utf-8", head=False):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        if not head:
            self.wfile.write(body)
            self.wfile.flush()
        self.close_connection = True
        print(f"SERVED {urlparse(self.path).path} -> HTTP {status} ({len(body):,} bytes)", flush=True)

    def do_GET(self):
        route = urlparse(self.path).path
        print(f"REQUEST {self.command} {route}", flush=True)
        if route == "/health":
            self.reply(200, b'{"service":"elf-exchange-frontend","status":"ok"}', "application/json")
            return
        if route.startswith("/api/"):
            self.unavailable()
            return
        if route == "/favicon.ico":
            self.reply(204, b"", "image/x-icon")
            return
        if route in PAGES:
            self.reply(200, PAGES[route])
            return
        self.reply(404, b"Preview page not found.", "text/plain; charset=utf-8")

    def do_HEAD(self):
        route = urlparse(self.path).path
        if route in PAGES:
            self.reply(200, PAGES[route], head=True)
        else:
            self.reply(404, b"", "text/plain; charset=utf-8", head=True)

    def do_POST(self):
        self.unavailable()

    def unavailable(self):
        body = json.dumps({"detail": "This is the frontend preview server. Open the page with ?demo=1, or use the team's game backend."}).encode()
        self.reply(503, body, "application/json")

    def log_message(self, *args):
        pass


def verify_and_open(port, open_browser=False):
    """Check directly from this PC, without browser or environment proxies."""
    pages = [("Workshop", "/?demo=1"), ("Room", "/screen?demo=1")]
    for attempt in range(3):
        checks = []
        for label, route in pages:
            connection = http.client.HTTPConnection("127.0.0.1", port, timeout=3)
            try:
                connection.request("GET", route)
                response = connection.getresponse()
                content = response.read()
                valid = response.status == 200 and b"workshop-canvas" in content
                checks.append(valid)
                if valid:
                    print(f"CHECK OK: {label} returned HTTP 200 ({len(content):,} bytes)", flush=True)
                elif attempt == 2:
                    print(f"CHECK FAILED: {label} returned HTTP {response.status}", flush=True)
            except OSError as error:
                checks.append(False)
                if attempt == 2:
                    print(f"CHECK FAILED: {label}: {error}", flush=True)
            finally:
                connection.close()
        if all(checks):
            if open_browser:
                for _, route in pages:
                    webbrowser.open(f"http://127.0.0.1:{port}{route}", new=2)
                print("Opened both displays in this PC's default browser.", flush=True)
            print("Keep the server window open. Use the browser on this same PC.", flush=True)
            return True
        if attempt < 2:
            time.sleep(.3)
    print("Local checks failed. Copy the CHECK FAILED lines for troubleshooting.", flush=True)
    return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--open", action="store_true", help="Check the pages and open them in this PC's default browser")
    args = parser.parse_args()
    try:
        server = PreviewServer(("127.0.0.1", args.port), FrontendPreview)
    except OSError as error:
        print("The port may already have a server. Checking the existing preview...", flush=True)
        if verify_and_open(args.port, args.open):
            return 0
        print("Could not start the preview:", error, flush=True)
        print("Stop an older preview with Ctrl+C in its terminal, then run this launcher again.", flush=True)
        return 1
    print("\nElf Exchange frontend is running. Keep this window open.\n", flush=True)
    print(f"Workshop: http://127.0.0.1:{args.port}/?demo=1", flush=True)
    print(f"Room:     http://127.0.0.1:{args.port}/screen?demo=1\n", flush=True)
    print("These are simulated frontend previews. Press Ctrl+C to stop.\n", flush=True)
    threading.Thread(target=verify_and_open, args=(args.port, args.open), daemon=True).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

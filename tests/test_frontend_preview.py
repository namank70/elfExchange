"""Validate HTTP responses without network sockets or third-party packages."""
import contextlib
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("preview_frontend", Path(__file__).resolve().parents[1] / "preview_frontend.py")
preview = importlib.util.module_from_spec(spec)
spec.loader.exec_module(preview)


class LocalRequest:
    def __init__(self, request):
        self.input = io.BytesIO(request)
        self.output = io.BytesIO()

    def makefile(self, *_args, **_kwargs):
        return self.input

    def settimeout(self, value):
        pass

    def sendall(self, data):
        self.output.write(data)


def request(route, method="GET"):
    sock = LocalRequest(f"{method} {route} HTTP/1.0\r\nHost: localhost\r\n\r\n".encode())
    with contextlib.redirect_stdout(io.StringIO()):
        preview.FrontendPreview(sock, ("127.0.0.1", 12345), SimpleNamespace(server_name="localhost", server_port=8765))
    return sock.output.getvalue().split(b"\r\n\r\n", 1)


class PreviewTests(unittest.TestCase):
    def test_both_pages_are_complete_html_with_correct_length(self):
        for route in ("/?demo=1", "/screen?demo=1"):
            headers, body = request(route)
            self.assertIn(b"200 OK", headers)
            self.assertIn(b"Content-Type: text/html; charset=utf-8", headers)
            self.assertIn(f"Content-Length: {len(body)}".encode(), headers)
            self.assertIn(b"workshop-canvas", body)

    def test_health_does_not_need_file_serving_or_mime_lookup(self):
        headers, body = request("/health")
        self.assertIn(b"200 OK", headers)
        self.assertIn(b'"status":"ok"', body)

    def test_html_does_not_invoke_windows_mime_registry(self):
        with patch("mimetypes.guess_type", side_effect=RuntimeError("MIME lookup must not run")):
            headers, body = request("/")
        self.assertIn(b"200 OK", headers)
        self.assertGreater(len(body), 90000)

    def test_no_directory_traversal_or_project_source_serving(self):
        for route in ("/../CONTRACT.md", "/server.py", "/static/", "/.git/config"):
            headers, _ = request(route)
            self.assertIn(b"404", headers)

    def test_live_api_is_explicitly_unavailable_in_preview(self):
        headers, body = request("/api/me?token=synthetic")
        self.assertIn(b"503", headers)
        self.assertIn(b"frontend preview server", body)

    def test_head_returns_headers_only(self):
        headers, body = request("/", "HEAD")
        self.assertIn(b"200 OK", headers)
        self.assertIn(b"Content-Length:", headers)
        self.assertEqual(body, b"")


if __name__ == "__main__":
    unittest.main()

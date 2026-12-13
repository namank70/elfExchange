"""Integration checks for the delivered pages and credential-free mock runtime."""
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

os.environ["MOCK"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fastapi.testclient import TestClient
import server


class WorkshopIntegration(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(server.app)

    def test_real_backend_serves_both_self_contained_pages(self):
        for path, mode in (("/", "player"), ("/screen", "screen")):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200)
            self.assertIn("text/html", response.headers["content-type"])
            self.assertIn('data-mode="' + mode + '"', response.text)
            self.assertIn('id="workshop-canvas"', response.text)
            self.assertNotIn("coming soon", response.text)
            self.assertEqual(response.headers["x-elf-exchange-mode"], "mock")
            self.assertEqual(response.headers["cache-control"], "no-store")

    def test_mock_catalog_and_api_require_no_external_store(self):
        with patch("requests.sessions.Session.request", side_effect=AssertionError("External I/O in mock mode")):
            products = server.store.catalog()
            self.assertGreaterEqual(len(products), 12)
            self.assertTrue(server.store.search("blanket", 50))
            response = self.client.get("/api/screen")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["x-elf-exchange-mode"], "mock")
            self.assertFalse(response.json()["host"])
            # Runtime metadata is a header; the agreed response shapes remain intact.
            self.assertNotIn("mode", response.json())
            self.assertNotIn("mock", response.json())

    def test_qr_is_available_from_the_same_backend(self):
        response = self.client.get("/qr.svg")
        self.assertEqual(response.status_code, 200)
        self.assertIn("image/svg+xml", response.headers["content-type"])
        self.assertIn("<svg", response.text)


if __name__ == "__main__":
    unittest.main()

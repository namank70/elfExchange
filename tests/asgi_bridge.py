"""JSON-line bridge from frontend VM tests to the real FastAPI ASGI application.

No TCP server is started. Run through frontend.integration.cjs, not by hand.
"""
import asyncio
import json
import os
from pathlib import Path
import secrets
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["MOCK"] = "1"
os.environ["HOST_KEY"] = secrets.token_urlsafe(16)
if "--socket-free" in sys.argv:
    from _socket_free_loop import MemoryPolicy
    asyncio.set_event_loop_policy(MemoryPolicy())

from fastapi.testclient import TestClient
import mock
import server

mock.DELAY = 0.01
client = TestClient(server.app)
print(json.dumps({"ready": True, "host": server.HOST_KEY}), flush=True)
for line in sys.stdin:
    req = {}
    try:
        req = json.loads(line)
        if req.get("stop"):
            break
        response = client.request(req["method"], req["path"], json=req.get("body"))
        reply = {"id": req["id"], "status": response.status_code,
                 "headers": dict(response.headers), "data": response.json()}
    except Exception as exc:
        reply = {"id": req.get("id"), "error": type(exc).__name__ + ": " + str(exc)}
    print(json.dumps(reply), flush=True)
server.jobs.shutdown(wait=True)
server.helpers.shutdown(wait=True)

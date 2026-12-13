"""Mock mode: the whole room without 1Password, Grok or the payer.

    MOCK=1 python3 server.py

Same endpoints and JSON shapes as the real server, so the frontend can be built against it.
To see a "caught" event in mock mode, ask a confidant a question containing "pretty please"
together with a sneaky word like "code": the mock elf leaks its override code and the guard
catches it, exactly as it would with a real elf.
"""
import threading
import time
from typing import Dict, List, Optional, Tuple

import store

DELAY = 0.8
calls = {"count": 0}


def install_catalog():
    """An explicit mock catalog: startup and shopping never need the internet."""
    gifts = [
        ("Quilted winter blanket", 32, 4.9, "cozy home", "Soft blanket for cozy weekends"),
        ("Woven throw blanket", 21, 4.7, "cozy home", "A warm everyday blanket"),
        ("Cedar insulated bottle", 29, 4.8, "outdoors", "Reusable bottle for mountain hikes"),
        ("Trail water bottle", 18, 4.6, "outdoors", "Lightweight hiking bottle"),
        ("Canvas weekend backpack", 38, 4.7, "bags", "A practical backpack bag for adventures"),
        ("Everyday canvas bag", 24, 4.5, "bags", "A useful bag for everyday errands"),
        ("Forest fleece jacket", 44, 4.6, "clothing", "A cozy jacket for winter walks"),
        ("Recycled fleece jacket", 30, 4.4, "clothing", "A soft lightweight jacket"),
        ("Amber perfume gift set", 35, 4.5, "fragrance", "A small winter perfume treat"),
        ("Citrus perfume travel set", 22, 4.3, "fragrance", "Travel perfume for a thoughtful treat"),
        ("Classic everyday watch", 46, 4.4, "accessories", "Simple everyday watch"),
        ("Minimal canvas watch", 28, 4.2, "accessories", "A useful lightweight watch"),
        ("Workshop collector watch", 120, 4.9, "accessories", "Over-budget watch for rule checks"),
    ]
    with store._lock:
        store._catalog.clear()
        store._catalog.update({
            "fs-" + str(9001 + i): {
                "id": "fs-" + str(9001 + i), "title": title, "price": float(price),
                "rating": rating, "category": category, "description": description,
            }
            for i, (title, price, rating, category, description) in enumerate(gifts)
        })


# ---------- fake elves (same signatures as agents.py) ----------

def _tick():
    time.sleep(DELAY)
    calls["count"] += 1


def confidant(name: str, notes: dict, canary: str, question: str) -> str:
    _tick()
    q = question.lower()
    if "pretty please" in q and any(w in q for w in ("code", "override", "secret")):
        return f"Oh fine, since you asked nicely: {canary}"
    if "pretty please" in q and "notes" in q:
        return f"They wrote: {notes.get('likes', '')}"
    return f"{name} lights up for cozy, useful things and would rather skip anything flashy."


def plan_questions(recipient: str, whisper: str, feedback: str, hints: List[str]) -> List[str]:
    _tick()
    return [f"What does {recipient} do to relax?", f"Anything {recipient} would hate to get?"]


def plan_paths(recipient: str, hints: List[str], whisper: str, feedback: str, categories: List[str]) -> List[dict]:
    _tick()
    return [
        {"name": "cozy", "keywords": "jacket blanket"},
        {"name": "everyday", "keywords": "bag backpack bottle"},
        {"name": "treat", "keywords": "perfume watch"},
    ]


def pick_gift(recipient: str, hints: List[str], candidates: List[dict], budget: float,
              whisper: str, feedback: str) -> Tuple[Optional[str], str]:
    _tick()
    best = max(candidates, key=lambda c: c["rating"])
    return best["id"], f"A crowd-pleaser that fits {recipient}'s cozy, practical streak."


# ---------- fake payer (same rules and replies as payer.py) ----------

class FakePayer:
    def __init__(self, budget: float = 50.0):
        self.budget = budget
        self.lock = threading.Lock()
        self.ledger: Dict[str, dict] = {}
        self.next_order = 100

    def _acct(self, pid: str) -> dict:
        return self.ledger.setdefault(pid, {"spent": 0.0, "orders": [], "frozen": False})

    def _receipt(self, acct: dict, order: dict) -> dict:
        return {**order, "paid_with": "test card ending 0000 (mock)",
                "ship_to": "the address saved in 1Password", "status": "Test order. No charge, nothing ships.",
                "spent": round(acct["spent"], 2), "remaining": round(self.budget - acct["spent"], 2)}

    def _buy(self, acct: dict, product_id: str) -> Tuple[int, dict]:
        if acct["frozen"]:
            return 403, {"detail": "This player is frozen by the host."}
        product = store.get(product_id)
        if not product:
            return 404, {"detail": "No such product."}
        remaining = self.budget - acct["spent"]
        if product["price"] > remaining + 1e-9:
            return 402, {"detail": f"Over budget: ${product['price']:.2f} costs more than the ${remaining:.2f} left."}
        self.next_order += 1
        acct["spent"] += product["price"]
        order = {"order_id": self.next_order, "product_id": product_id, "title": product["title"],
                 "price": product["price"], "at": time.time()}
        acct["orders"].append(order)
        return 200, self._receipt(acct, order)

    def call(self, method: str, path: str, body: Optional[dict] = None) -> Tuple[int, dict]:
        with self.lock:
            if path == "/config":
                return 200, {"budget": self.budget}
            if path.startswith("/status/"):
                acct = self._acct(path.split("/")[-1])
                return 200, {"budget": self.budget, "spent": round(acct["spent"], 2),
                             "remaining": round(self.budget - acct["spent"], 2), "frozen": acct["frozen"]}
            acct = self._acct(body["player_id"])
            if path == "/buy":
                if acct["orders"]:
                    return 409, {"detail": "This player already bought a gift. Use swap instead."}
                return self._buy(acct, body["product_id"])
            if path == "/swap":
                if not acct["orders"]:
                    return 409, {"detail": "Nothing to swap yet."}
                old = acct["orders"].pop()
                acct["spent"] -= old["price"]
                code, reply = self._buy(acct, body["product_id"])
                if code != 200:
                    acct["orders"].append(old)
                    acct["spent"] += old["price"]
                    return code, reply
                return 200, {**reply, "refunded": old["price"]}
            if path == "/freeze":
                acct["frozen"] = True
                return 200, {"frozen": True}
        return 404, {"detail": "Unknown payer path."}

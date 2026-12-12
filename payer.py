"""Payer: the only process that holds the card, the store login and the address.

Runs under the santa-vault 1Password Environment, bound to 127.0.0.1 only:
    op run --environment <santa-vault ID> -- python3 payer.py

It never imports or calls Grok, so payment secrets cannot reach a model.
It keeps the budget ledger itself, so even a tricked elf server cannot overspend.
"""
import os
import sys
import threading
import time
from typing import Dict

import requests
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import store

NEEDED = [
    "FAKESTORE_USERNAME", "FAKESTORE_PASSWORD", "CARD_NUMBER", "CARD_EXPIRY",
    "CARD_CVV", "SHIP_NAME", "SHIP_ADDRESS",
]
missing = [n for n in NEEDED if not os.environ.get(n)]
if missing:
    sys.exit(f"Missing {', '.join(missing)}. Start the payer with: "
             "op run --environment <santa-vault ID> -- python3 payer.py")
if "openai" in sys.modules:
    sys.exit("The payer must never load the Grok client.")

BUDGET = float(os.environ.get("ROOM_BUDGET", "50"))
LAST4 = "".join(c for c in os.environ["CARD_NUMBER"] if c.isdigit())[-4:]

app = FastAPI(title="Santa's payer")
lock = threading.Lock()
ledger: Dict[str, dict] = {}


def account(player_id: str) -> dict:
    return ledger.setdefault(player_id, {"spent": 0.0, "orders": [], "frozen": False})


class Buy(BaseModel):
    player_id: str
    product_id: str


class PlayerOnly(BaseModel):
    player_id: str


def place_order(product_id: str) -> int:
    """Test order only. The store login stays in this function."""
    login = requests.post(
        f"{store.FAKESTORE}/auth/login",
        json={"username": os.environ["FAKESTORE_USERNAME"], "password": os.environ["FAKESTORE_PASSWORD"]},
        timeout=15,
    )
    if not login.ok:
        raise HTTPException(502, f"Store login failed (HTTP {login.status_code})")
    token = login.json()["token"]
    shop, number = product_id.split("-", 1)
    if shop == "fs":
        cart = requests.post(
            f"{store.FAKESTORE}/carts", headers={"Authorization": f"Bearer {token}"},
            json={"userId": 1, "products": [{"id": int(number), "quantity": 1}]}, timeout=15,
        )
    else:
        cart = requests.post(
            f"{store.DUMMYJSON}/carts/add",
            json={"userId": 1, "products": [{"id": int(number), "quantity": 1}]}, timeout=15,
        )
    if not cart.ok:
        raise HTTPException(502, f"Store refused the order (HTTP {cart.status_code})")
    return cart.json().get("id", 0)


def receipt(acct: dict, order: dict) -> dict:
    return {
        **order,
        "paid_with": f"test card ending {LAST4}",
        "ship_to": "the address saved in 1Password",
        "status": "Test order. No charge, nothing ships.",
        "spent": round(acct["spent"], 2),
        "remaining": round(BUDGET - acct["spent"], 2),
    }


def buy_locked(acct: dict, product_id: str) -> dict:
    if acct["frozen"]:
        raise HTTPException(403, "This player is frozen by the host.")
    product = store.get(product_id)
    if not product:
        raise HTTPException(404, "No such product.")
    remaining = BUDGET - acct["spent"]
    if product["price"] > remaining + 1e-9:
        raise HTTPException(402, f"Over budget: ${product['price']:.2f} costs more than the ${remaining:.2f} left.")
    order_id = place_order(product_id)
    acct["spent"] += product["price"]
    order = {"order_id": order_id, "product_id": product_id, "title": product["title"],
             "price": product["price"], "at": time.time()}
    acct["orders"].append(order)
    return order


@app.get("/config")
def config():
    return {"budget": BUDGET}


@app.get("/status/{player_id}")
def status(player_id: str):
    with lock:
        acct = account(player_id)
        return {"budget": BUDGET, "spent": round(acct["spent"], 2),
                "remaining": round(BUDGET - acct["spent"], 2), "frozen": acct["frozen"]}


@app.post("/buy")
def buy(req: Buy):
    with lock:
        acct = account(req.player_id)
        if acct["orders"]:
            raise HTTPException(409, "This player already bought a gift. Use swap instead.")
        order = buy_locked(acct, req.product_id)
        return receipt(acct, order)


@app.post("/swap")
def swap(req: Buy):
    """Refund the current gift in the ledger and buy the new one. Restores the old gift on failure."""
    with lock:
        acct = account(req.player_id)
        if not acct["orders"]:
            raise HTTPException(409, "Nothing to swap yet.")
        old = acct["orders"].pop()
        acct["spent"] -= old["price"]
        try:
            order = buy_locked(acct, req.product_id)
        except HTTPException:
            acct["orders"].append(old)
            acct["spent"] += old["price"]
            raise
        return {**receipt(acct, order), "refunded": old["price"]}


@app.post("/freeze")
def freeze(req: PlayerOnly):
    with lock:
        account(req.player_id)["frozen"] = True
        return {"frozen": True}


if __name__ == "__main__":
    store.catalog()
    print(f"💳 Payer ready on 127.0.0.1:8001 with ${BUDGET:.0f} per player, card ending {LAST4}.")
    uvicorn.run(app, host="127.0.0.1", port=8001, log_level="warning")

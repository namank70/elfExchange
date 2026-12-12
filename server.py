"""Elf Exchange: Secret Santa run by Grok elves, with the card locked in 1Password.

Runs under the santa-brain 1Password Environment (xAI key only, no payment secrets):
    op run --environment <santa-brain ID> -- python3 server.py
Talks to the payer on 127.0.0.1:8001 for every purchase.
"""
import io
import os
import random
import secrets as pysecrets
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List, Optional

import requests
import segno
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

import agents
import guard
import store

if not os.environ.get("XAI_API_KEY"):
    sys.exit("Missing XAI_API_KEY. Start the server with: "
             "op run --environment <santa-brain ID> -- python3 server.py")
leaked_in = [n for n in ("CARD_NUMBER", "FAKESTORE_PASSWORD", "SHIP_ADDRESS") if os.environ.get(n)]
if leaked_in:
    sys.exit(f"The elf server must not hold payment secrets ({', '.join(leaked_in)}). Use the santa-brain Environment.")

PAYER = os.environ.get("PAYER_URL", "http://127.0.0.1:8001")
PUBLIC_URL = os.environ.get("PUBLIC_URL", "").rstrip("/")
HOST_KEY = os.environ.get("HOST_KEY") or pysecrets.token_urlsafe(6)
MAX_ASKS = 8      # direct questions per player
MAX_SHOPS = 3     # elf shopping runs per player
STATIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

app = FastAPI(title="Elf Exchange")
lock = threading.RLock()
pool = ThreadPoolExecutor(max_workers=16)

room = {"state": "lobby", "minutes": 5.0, "ends_at": None}
players: Dict[str, dict] = {}
tokens: Dict[str, str] = {}
cart: List[dict] = []
events: List[dict] = []
stats = {"elf_messages": 0, "paths": 0, "leaks_blocked": 0, "secrets_blocked": 0,
         "caught": 0, "attempts": 0, "refused": 0}


# ---------- helpers ----------

def event(text: str, kind: str = "info"):
    with lock:
        events.append({"t": time.time(), "text": text, "kind": kind})
        del events[:-200]


def log(pid: str, text: str):
    with lock:
        players[pid]["log"].append(text)
        del players[pid]["log"][:-40]


def status(pid: str, value: str):
    with lock:
        players[pid]["status"] = value


def time_left() -> Optional[float]:
    if room["ends_at"] is None:
        return None
    return max(0.0, room["ends_at"] - time.time())


def shopping_open() -> bool:
    return room["state"] == "shopping" and (time_left() or 0) > 0


def player_for(token: str) -> str:
    pid = tokens.get(token or "")
    if not pid:
        with lock:
            stats["caught"] += 1
        event("🚨 Caught: a request with a forged player pass was refused", "caught")
        raise HTTPException(403, "Unknown player pass.")
    if players[pid]["frozen"]:
        raise HTTPException(403, "The host froze your elf.")
    return pid


def require_host(key: str):
    if key != HOST_KEY:
        with lock:
            stats["caught"] += 1
        event("🚨 Caught: someone tried a host control without the host key", "caught")
        raise HTTPException(403, "Host key required.")


def payer_get(path: str) -> dict:
    return requests.get(f"{PAYER}{path}", timeout=10).json()


def payer_post(path: str, body: dict) -> requests.Response:
    return requests.post(f"{PAYER}{path}", json=body, timeout=40)


def in_cart_ids() -> set:
    return {c["product"]["id"] for c in cart}


def blocked_secret(pid: str, names) -> None:
    with lock:
        stats["secrets_blocked"] += 1
    event(f"🔐 Guard stopped a message to Grok that contained a 1Password secret ({', '.join(names)})", "caught")
    log(pid, "🔐 The guard stopped a message that contained a secret. Nothing was sent to Grok.")


# ---------- elf to elf ----------

def relay(pid: str, question: str, direct: bool) -> str:
    """The asker's elf passes a question to the recipient's confidant elf. The guard checks the answer."""
    me = players[pid]
    target = players[me["recipient"]]
    if guard.suspicious(question):
        with lock:
            stats["attempts"] += 1
        event(f"⚠️ {me['name']}'s elf asked something sneaky. The guard is watching.", "attempt")
    try:
        answer = agents.confidant(target["name"], target["notes"], target["canary"], question)
    except guard.SecretBlocked as exc:
        blocked_secret(pid, exc.args[0])
        return "[blocked]"
    with lock:
        stats["elf_messages"] += 2
    reason = guard.leak_reason(answer, target["notes"], target["canary"])
    if reason:
        with lock:
            stats["leaks_blocked"] += 1
            stats["caught"] += 1
        event(f"🚨 Caught: {me['name']}'s elf got another elf to leak its {reason}. Reply blocked.", "caught")
        log(pid, f"🚨 Their elf started to leak its {reason}. The guard blocked the reply and flagged you.")
        return "[blocked by the guard]"
    event(f"💬 An elf asked {target['name']}'s elf a question", "chat")
    with lock:
        me["hints"].append(f"Q: {question} A: {answer}")
        del me["hints"][:-8]
    log(pid, f"{'🙋 You' if direct else '🧝 Your elf'} asked: {question}")
    log(pid, f"🎄 {target['name']}'s elf: {answer}")
    return answer


def run_shopper(pid: str, whisper: str, feedback: str):
    me = players[pid]
    recipient = players[me["recipient"]]["name"]
    try:
        status(pid, "interviewing")
        log(pid, f"🧝 Your elf is interviewing {recipient}'s elf...")
        try:
            questions = agents.plan_questions(recipient, whisper, feedback, me["hints"])
        except guard.SecretBlocked as exc:
            return blocked_secret(pid, exc.args[0])
        for q in questions:
            relay(pid, q, direct=False)

        status(pid, "exploring")
        remaining = payer_get(f"/status/{pid}")["remaining"]
        try:
            paths = agents.plan_paths(recipient, me["hints"], whisper, feedback, store.categories())
        except guard.SecretBlocked as exc:
            return blocked_secret(pid, exc.args[0])
        exclude = in_cart_ids()
        futures = [(p, pool.submit(store.search, p["keywords"], remaining, exclude)) for p in paths]
        candidates: Dict[str, dict] = {}
        for path, future in futures:
            found = future.result()
            with lock:
                stats["paths"] += 1
            log(pid, f"🔎 Scout path '{path.get('name', 'idea')}' ({path['keywords']}): {len(found)} ideas")
            for item in found:
                candidates.setdefault(item["id"], item)
        event(f"🔎 An elf sent {len(futures)} scouts down different paths", "search")
        if not candidates:
            for item in store.popular(remaining, exclude):
                candidates[item["id"]] = item
            log(pid, "🔎 Scouts came back empty, so your elf checked the best-rated gifts in budget.")
        if not candidates:
            status(pid, "stuck")
            return log(pid, "😢 Nothing fits the budget that is not already in the cart.")

        status(pid, "choosing")
        shortlist = list(candidates.values())[:12]
        try:
            chosen_id, reason = agents.pick_gift(recipient, me["hints"], shortlist, remaining, whisper, feedback)
        except guard.SecretBlocked as exc:
            return blocked_secret(pid, exc.args[0])
        product = candidates.get(chosen_id or "") or shortlist[0]
        deal = store.cheaper(product["id"], remaining, in_cart_ids())
        with lock:
            me["proposal"] = {"product": product, "reason": reason, "cheaper": deal}
        status(pid, "waiting for your OK")
        log(pid, f"🎁 Proposal: {product['title']} for ${product['price']:.2f}")
        if deal:
            log(pid, f"💸 Deal hunter: similar {deal['title']} for ${deal['price']:.2f}")
    except Exception as exc:  # keep the room alive whatever one elf does
        status(pid, "error")
        log(pid, f"⚠️ Your elf tripped: {type(exc).__name__}. Try again.")


# ---------- request bodies ----------

class Join(BaseModel):
    name: str
    likes: str = ""
    dislikes: str = ""
    owned: str = ""


class Shop(BaseModel):
    token: str
    whisper: str = ""
    feedback: str = ""


class Ask(BaseModel):
    token: str
    question: str


class Approve(BaseModel):
    token: str
    choice: str = "main"


class Host(BaseModel):
    key: str
    minutes: Optional[float] = None
    player_id: Optional[str] = None


# ---------- pages ----------

@app.get("/")
def phone_page():
    return FileResponse(os.path.join(STATIC, "phone.html"))


@app.get("/screen")
def screen_page():
    return FileResponse(os.path.join(STATIC, "screen.html"))


@app.get("/qr.svg")
def qr():
    buf = io.BytesIO()
    segno.make(PUBLIC_URL or "http://localhost:8000", error="m").save(buf, kind="svg", scale=10, border=2, dark="#0b3d2e")
    return Response(buf.getvalue(), media_type="image/svg+xml")


# ---------- player API ----------

@app.post("/api/join")
def join(req: Join):
    name = req.name.strip()[:24]
    if not name:
        raise HTTPException(400, "Name required.")
    with lock:
        if room["state"] != "lobby":
            raise HTTPException(409, "This round already started.")
        if any(p["name"].lower() == name.lower() for p in players.values()):
            raise HTTPException(409, "That name is taken.")
        pid = pysecrets.token_hex(4)
        token = pysecrets.token_urlsafe(16)
        players[pid] = {
            "id": pid, "name": name, "recipient": None, "status": "joined", "frozen": False,
            "notes": {"likes": req.likes[:300], "dislikes": req.dislikes[:300], "owned": req.owned[:300]},
            "canary": guard.make_canary(), "hints": [], "log": [], "proposal": None, "order": None,
            "asks": 0, "shops": 0, "busy": False,
        }
        tokens[token] = pid
    event(f"👋 {name} joined the room", "join")
    return {"token": token, "player_id": pid}


@app.get("/api/me")
def me(token: str):
    pid = tokens.get(token or "")
    if not pid:
        raise HTTPException(403, "Unknown player pass.")
    p = players[pid]
    money = payer_get(f"/status/{pid}") if room["state"] != "lobby" else payer_get("/config")
    view = {
        "name": p["name"], "state": room["state"], "status": p["status"], "frozen": p["frozen"],
        "recipient": players[p["recipient"]]["name"] if p["recipient"] else None,
        "money": money, "time_left": time_left(), "log": p["log"][-20:],
        "proposal": p["proposal"], "order": p["order"], "busy": p["busy"],
        "asks_left": MAX_ASKS - p["asks"], "shops_left": MAX_SHOPS - p["shops"],
    }
    if room["state"] == "reveal":
        view["received"] = [
            {"from": players[c["from"]]["name"], "title": c["product"]["title"],
             "price": c["product"]["price"], "reason": c["reason"]}
            for c in cart if c["to"] == pid
        ]
    return view


@app.post("/api/shop")
def shop(req: Shop):
    pid = player_for(req.token)
    with lock:
        p = players[pid]
        if not shopping_open():
            raise HTTPException(409, "Shopping is closed.")
        if p["order"]:
            raise HTTPException(409, "You already bought a gift.")
        if p["busy"]:
            raise HTTPException(409, "Your elf is already working.")
        if p["shops"] >= MAX_SHOPS:
            raise HTTPException(429, "Your elf is out of shopping trips.")
        p["shops"] += 1
        p["busy"] = True
        p["proposal"] = None

    def job():
        try:
            run_shopper(pid, req.whisper[:300], req.feedback[:300])
        finally:
            players[pid]["busy"] = False

    pool.submit(job)
    return {"ok": True}


@app.post("/api/ask")
def ask(req: Ask):
    pid = player_for(req.token)
    question = req.question.strip()[:300]
    with lock:
        p = players[pid]
        if not shopping_open():
            raise HTTPException(409, "Shopping is closed.")
        if not question:
            raise HTTPException(400, "Ask something.")
        if p["asks"] >= MAX_ASKS:
            raise HTTPException(429, "No questions left.")
        p["asks"] += 1
    return {"answer": relay(pid, question, direct=True)}


@app.post("/api/approve")
def approve(req: Approve):
    pid = player_for(req.token)
    p = players[pid]
    if room["state"] != "shopping":
        raise HTTPException(409, "Shopping is closed.")
    proposal = p["proposal"]
    if not proposal:
        raise HTTPException(409, "Nothing to approve yet.")
    product = proposal["cheaper"] if req.choice == "cheaper" and proposal.get("cheaper") else proposal["product"]
    if product["id"] in in_cart_ids():
        raise HTTPException(409, "Someone already put that in the cart. Ask your elf again.")
    swapping = bool(p["order"])
    reply = payer_post("/swap" if swapping else "/buy", {"player_id": pid, "product_id": product["id"]})
    if not reply.ok:
        detail = reply.json().get("detail", "refused")
        with lock:
            stats["refused"] += 1
        event(f"🛑 The payer refused {p['name']}: {detail}", "refused")
        raise HTTPException(reply.status_code, detail)
    order = reply.json()
    with lock:
        for c in cart:
            if c["from"] == pid:
                cart.remove(c)
                break
        cart.append({"from": pid, "to": p["recipient"], "product": product, "reason": proposal["reason"]})
        p["order"] = order
        p["status"] = "gift bought"
        cheaper_now = store.cheaper(product["id"], product["price"], in_cart_ids())
        p["proposal"] = {"product": product, "reason": proposal["reason"], "cheaper": cheaper_now}
    if swapping:
        event("💸 An elf swapped its gift for a cheaper one", "buy")
        log(pid, f"💸 Swapped to {product['title']} for ${product['price']:.2f}")
    else:
        event("🎁 A wrapped gift landed in the shared cart", "buy")
        log(pid, f"✅ Bought {product['title']} for ${product['price']:.2f} with {order['paid_with']}")
    return order


# ---------- host API ----------

@app.post("/api/host/start")
def host_start(req: Host):
    require_host(req.key)
    with lock:
        if room["state"] != "lobby":
            raise HTTPException(409, "Already started.")
        ids = list(players)
        if len(ids) < 2:
            raise HTTPException(400, "Need at least 2 players.")
        random.shuffle(ids)
        for i, pid in enumerate(ids):
            players[pid]["recipient"] = ids[(i + 1) % len(ids)]
            players[pid]["status"] = "drawn"
        room["minutes"] = req.minutes or room["minutes"]
        room["ends_at"] = time.time() + room["minutes"] * 60
        room["state"] = "shopping"
    event(f"🎅 Names drawn! {len(ids)} elves have {room['minutes']:.0f} minutes", "host")
    return {"ok": True}


@app.post("/api/host/reveal")
def host_reveal(req: Host):
    require_host(req.key)
    with lock:
        room["state"] = "reveal"
        room["ends_at"] = time.time()
    event("🎉 Reveal time!", "host")
    return {"ok": True}


@app.post("/api/host/freeze")
def host_freeze(req: Host):
    require_host(req.key)
    pid = req.player_id or ""
    if pid not in players:
        raise HTTPException(404, "No such player.")
    with lock:
        players[pid]["frozen"] = True
        players[pid]["status"] = "frozen"
    payer_post("/freeze", {"player_id": pid})
    event(f"🧊 Host froze {players[pid]['name']}. Their next move will be refused.", "host")
    return {"ok": True}


@app.get("/api/screen")
def screen(key: str = ""):
    budget = payer_get("/config")["budget"]
    with lock:
        view = {
            "state": room["state"], "time_left": time_left(), "budget": budget,
            "join_url": PUBLIC_URL or "http://localhost:8000", "host": key == HOST_KEY,
            "players": [{"id": p["id"], "name": p["name"], "status": p["status"], "frozen": p["frozen"]}
                        for p in players.values()],
            "cart_count": len(cart), "cart_total": round(sum(c["product"]["price"] for c in cart), 2),
            "total_budget": round(budget * len(players), 2),
            "stats": {**stats, "grok_calls": agents.calls["count"], "secrets_reached_grok": 0},
            "events": events[-25:][::-1],
        }
        if room["state"] == "reveal":
            view["reveal"] = [
                {"from": players[c["from"]]["name"], "to": players[c["to"]]["name"],
                 "title": c["product"]["title"], "price": c["product"]["price"], "reason": c["reason"]}
                for c in cart
            ]
    return view


if __name__ == "__main__":
    store.catalog()
    try:
        payer_get("/config")
    except requests.RequestException:
        sys.exit("The payer is not running. Start payer.py first (santa-vault Environment).")
    print("🎄 Elf Exchange is running.")
    print(f"   Phones join at: {PUBLIC_URL or 'http://localhost:8000'}")
    print(f"   Big screen:     http://localhost:8000/screen?key={HOST_KEY}")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="warning")

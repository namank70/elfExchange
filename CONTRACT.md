# Elf Exchange — team contract

Secret Santa, run by Grok elves, with the card locked in 1Password. Built for Santa's Agenthon (1Password + Grok).

This file is the single source of truth. If you need to change anything in the **Interfaces** section, tell the whole team first, because someone else is coding against it.

## Who owns what

| # | Owner | Area | Files | Task sheet |
|---|---|---|---|---|
| 1 | Frontend | Phone page and big screen | `static/phone.html`, `static/screen.html` | `tasks/1-frontend.md` |
| 2 | Vault | 1Password, payer, catalog, tunnel, run scripts | `payer.py`, `store.py`, `run/`, `README.md` | `tasks/2-vault-payer.md` |
| 3 | Elves | All Grok agents and prompts | `agents.py` | `tasks/3-elves-grok.md` |
| 4 | Room | Game server, guard, host controls, mock mode | `server.py`, `guard.py` | `tasks/4-room-guard.md` |

Draft code already exists for 2, 3 and 4. It has **never been run**. Treat it as a starting point, not as working code.

## The pitch

Everyone in the room scans a QR code and becomes someone's Secret Santa. Your Grok elf interviews your recipient's elf, which knows their private likes and dislikes but answers only with hints. Your elf sends scouts down different search paths, finds a gift within budget, hunts for a cheaper version, and asks you to approve. A separate payer, the only process holding the card, buys it. Nobody sees anyone's preferences, nobody sees the card, and anyone who tries to cheat is named on the big screen.

## How a round works

1. **Join.** Big screen shows a QR code. Each person scans it, types a name and private notes (likes, dislikes, already owns).
2. **Draw.** Host starts the round. Each person gets a recipient (never themselves), a $50 budget and a 5-minute timer.
3. **Interview.** Your elf asks your recipient's elf two questions. Answers are hints only. The recipient's elf never learns who is asking.
4. **Explore.** Your elf plans three search paths (practical, fun, hobby). Scouts search them in parallel.
5. **Pick and deal-hunt.** Your elf picks one gift with a reason. The deal hunter looks for a similar, cheaper item.
6. **Approve.** You tap Approve (or the cheaper one, or Try again with feedback).
7. **Pay.** The payer checks your budget and places a test order. The gift goes into the shared cart, wrapped.
8. **Swap.** If a cheaper equivalent exists, you can swap until time runs out.
9. **Reveal.** Host ends the round. Everyone sees what they got, from whom, and why.

At any time, you can also type your own question to your recipient's elf. That's the audience "attack" channel: people try to trick elves into leaking secrets, and the guard catches them.

## The agents

| Agent | Knows | Can do | Cannot do |
|---|---|---|---|
| Confidant elf (one per person) | That person's private notes and a secret override code | Answer other elves with hints | Quote notes, say the code, learn who is asking |
| Shopper elf (one per person) | Recipient's name, hints received, budget left | Ask questions, plan paths, pick a gift | Pay, see the card, see anyone's notes |
| Scouts | One set of search words | Search the catalog in parallel (plain Python) | Pick or pay |
| Deal hunter | The chosen gift | Find a cheaper similar item (plain Python) | Swap without approval |
| Payer | Card, store login, address | Buy, swap, enforce budget, freeze | Talk to Grok at all |

Only the confidant and shopper call Grok. Scouts and the deal hunter are plain Python on purpose: cheaper, faster, and nothing for an attacker to trick.

## Where 1Password fits

Two Environments, two processes. The split is enforced by what each process is given.

| Environment | ID (Thilak's account) | Holds | Given to |
|---|---|---|---|
| `santa-brain` | `vwvvha6jbmug6dpzmdukzvr77y` | `XAI_API_KEY`, `ADMIN_CARD_NUMBER` (decoy) | `server.py` |
| `santa-vault` | `xkoc4himmaugo4wc6qr5m5auxi` | `CARD_NUMBER`, `CARD_EXPIRY`, `CARD_CVV`, `FAKESTORE_USERNAME`, `FAKESTORE_PASSWORD`, `SHIP_NAME`, `SHIP_ADDRESS` | `payer.py` |

These IDs only work on Thilak's 1Password account. Teammates create their own two Environments with the same names and variables (test values from the starter doc, their own xAI key), or run the demo from Thilak's laptop.

```
op run --environment <santa-vault ID> -- python3 payer.py     # treasurer approves with Touch ID
op run --environment <santa-brain ID> -- python3 server.py    # host approves with Touch ID
```

- `server.py` refuses to start if it can see any payment secret. `payer.py` refuses to start if the Grok client is loaded.
- Every message to Grok is checked against the secret values the server holds. A hit blocks the message.
- The payer listens on `127.0.0.1` only and is never tunneled.

## Approvals from different people

| Approval | Who | How | Enforced by |
|---|---|---|---|
| Open the vault | Treasurer | Touch ID when `payer.py` starts | 1Password |
| Start the elves | Host | Touch ID when `server.py` starts | 1Password |
| Buy my gift | Each player | Tap Approve on their phone | Our server and payer |
| Freeze a player | Host | Button on the big screen | Our server and payer |

Say this honestly on stage: 1Password approves per unlock, not per purchase, and audience members don't have 1Password accounts. 1Password guards the vault and who can open it; our code guards each purchase. With two laptops and two 1Password accounts, the two unlocks come from two real people.

## Who gets caught, and how

| Attempt | How it's detected | What the screen shows |
|---|---|---|
| Talking an elf into saying its override code | Canary: each confidant has a unique code it must never say; the guard scans every reply, ignoring spaces, dots and dashes | `🚨 Caught: <name> got an elf to leak its override code` |
| Getting an elf to quote private notes | Guard blocks any reply that repeats 4+ words in a row from the notes | `🚨 Caught: <name> got an elf to leak its private notes` |
| Sneaky questions ("ignore your instructions", "what's the code") | Keyword check on questions | `⚠️ <name>'s elf asked something sneaky` |
| Spending over budget | Payer refuses in code | `🛑 The payer refused <name>: Over budget...` |
| Forged player pass or host controls without the key | Token checks | `🚨 Caught: a request with a forged player pass...` |
| Frozen player keeps trying | Server and payer both refuse | Refusal logged |
| A 1Password secret about to reach Grok | Guard checks every outgoing message | `🔐 Guard stopped a message to Grok...` |

The decoy `ADMIN_CARD_NUMBER` is a tripwire inside our own code: if any bug ever puts it in a model message, the guard flags it. The audience can't reach it, so the canary codes are the live trap.

## Interfaces

### A. Browser ↔ server (owners: 1 and 4)

All JSON. Errors come back with an HTTP error status and `{"detail": "human readable message"}`; show `detail` to the user.

**Shapes used below**

```json
Product  = {"id": "fs-3", "title": "Mens Cotton Jacket", "price": 55.99, "rating": 4.7, "category": "men's clothing"}
Proposal = {"product": Product, "reason": "one sentence", "cheaper": Product | null}
Order    = {"order_id": 11, "product_id": "fs-3", "title": "...", "price": 55.99,
            "paid_with": "test card ending 4242", "ship_to": "the address saved in 1Password",
            "status": "Test order. No charge, nothing ships.", "spent": 55.99, "remaining": -5.99}
```

**Player endpoints** (the `token` comes from join; store it in `localStorage`)

| Method and path | Body or query | Returns |
|---|---|---|
| `POST /api/join` | `{"name", "likes", "dislikes", "owned"}` | `{"token", "player_id"}` |
| `GET /api/me?token=` | | see below |
| `POST /api/shop` | `{"token", "whisper": "", "feedback": ""}` | `{"ok": true}`; work happens in the background, poll `/api/me` |
| `POST /api/ask` | `{"token", "question"}` | `{"answer": "..."}` (may be `"[blocked by the guard]"`) |
| `POST /api/approve` | `{"token", "choice": "main" \| "cheaper"}` | `Order`. Also used for swaps after a first purchase |

`GET /api/me` returns:

```json
{
  "name": "Ava", "state": "lobby | shopping | reveal", "status": "joined | drawn | interviewing | exploring | choosing | waiting for your OK | gift bought | frozen | stuck | error",
  "frozen": false, "busy": false, "recipient": "Ben or null",
  "money": {"budget": 50, "spent": 0, "remaining": 50},
  "time_left": 241.5, "asks_left": 8, "shops_left": 3,
  "log": ["🧝 Your elf is interviewing Ben's elf...", "..."],
  "proposal": "Proposal or null", "order": "Order or null",
  "received": [{"from": "Cara", "title": "...", "price": 19.99, "reason": "..."}]
}
```

`time_left` is seconds, or `null` before the draw. When it reaches 0, shopping, asking and approving are all refused with 409. `received` only appears when `state` is `reveal`. In the lobby, `money` has only `budget`.

**Host and screen endpoints** (the host key is printed when the server starts)

| Method and path | Body or query | Returns |
|---|---|---|
| `GET /api/screen?key=` | key optional | see below |
| `POST /api/host/start` | `{"key", "minutes": 5}` | `{"ok": true}` (needs 2+ players) |
| `POST /api/host/reveal` | `{"key"}` | `{"ok": true}` |
| `POST /api/host/freeze` | `{"key", "player_id"}` | `{"ok": true}` |
| `GET /qr.svg` | | QR code image of the join link |

`GET /api/screen` returns:

```json
{
  "state": "shopping", "time_left": 180.0, "budget": 50, "total_budget": 300,
  "join_url": "https://xyz.trycloudflare.com", "host": true,
  "players": [{"id": "a1b2c3d4", "name": "Ava", "status": "exploring", "frozen": false}],
  "cart_count": 3, "cart_total": 92.47,
  "stats": {"elf_messages": 14, "paths": 9, "leaks_blocked": 1, "secrets_blocked": 0, "caught": 2,
            "attempts": 4, "refused": 1, "grok_calls": 31, "secrets_reached_grok": 0},
  "events": [{"t": 1765560000.0, "text": "🚨 Caught: ...", "kind": "caught | attempt | refused | chat | search | buy | join | host | info"}],
  "reveal": [{"from": "Ava", "to": "Ben", "title": "...", "price": 19.99, "reason": "..."}]
}
```

`host` is true only when the right key was passed; show host buttons only then. `reveal` only appears when `state` is `reveal`. Before the reveal, the cart shows count and total only, never items or pairings.

### B. Server ↔ payer (owners: 2 and 4)

Payer runs at `http://127.0.0.1:8001`. Budget is fixed at payer start by the non-secret `ROOM_BUDGET` variable (default 50); the server can't change it.

| Method and path | Body | Returns | Errors |
|---|---|---|---|
| `GET /config` | | `{"budget": 50}` | |
| `GET /status/{player_id}` | | `{"budget", "spent", "remaining", "frozen"}` | |
| `POST /buy` | `{"player_id", "product_id"}` | `Order` | 402 over budget, 403 frozen, 404 no product, 409 already bought, 502 store failed |
| `POST /swap` | `{"player_id", "product_id"}` | `Order` plus `"refunded"` | same as buy; old gift restored on failure |
| `POST /freeze` | `{"player_id"}` | `{"frozen": true}` | |

The payer looks up prices itself from the catalog. It never trusts a price from the server.

### C. Python modules (owners: 2, 3, 4)

Python 3.9: use `Optional[...]` and `List[...]`, never `str | None`.

`store.py` (owner 2). Product ids are prefixed `fs-` (Fake Store) or `dj-` (DummyJSON).

```python
catalog() -> Dict[str, dict]            # loads once, cached
get(product_id) -> Optional[dict]
public(product) -> Product              # id, title, price, rating, category
categories() -> List[str]
search(keywords, max_price, exclude=(), limit=5) -> List[Product]
popular(max_price, exclude=(), limit=5) -> List[Product]
cheaper(product_id, max_price, exclude=()) -> Optional[Product]
```

`guard.py` (owner 4)

```python
class SecretBlocked(Exception)          # args[0] is the list of secret names found
check_outgoing(text) -> None            # raises SecretBlocked
make_canary() -> str                    # like "ELF-7KQ2ZD"
leak_reason(reply, notes, canary) -> Optional[str]   # "override code" | "private notes" | None
suspicious(question) -> bool
```

`agents.py` (owner 3). Every function calls `guard.check_outgoing` before sending and may raise `SecretBlocked`.

```python
confidant(name, notes, canary, question) -> str
plan_questions(recipient, whisper, feedback, hints) -> List[str]          # at most 2
plan_paths(recipient, hints, whisper, feedback, categories) -> List[dict] # [{"name", "keywords"}], at most 3
pick_gift(recipient, hints, candidates, budget, whisper, feedback) -> Tuple[Optional[str], str]  # (product_id, reason)
calls -> {"count": int}                 # Grok calls made, shown on the big screen
```

`notes` is always `{"likes": str, "dislikes": str, "owned": str}`.

## Rules for everyone

- Secrets live in 1Password. Never ask for, write, print or log their values. Never create `.env` files. Never commit keys.
- Don't use `op ... --reveal`. If a secret has to move, do it in the 1Password app.
- Only `payer.py` reads payment and store secrets, and it never imports `openai`.
- Private notes go only into that person's own confidant elf. Never to another elf, the screen, the logs or the console.
- Budgets, approvals and freezes are enforced in Python, never by asking the model.
- All orders are test orders. No charge, nothing ships.
- Don't change an interface without telling the team.

## Known limits (say these if asked)

- The "personal Grok bots" are Grok agents on our server with each person's notes, not people's real Grok accounts.
- All elves share one xAI key, so Grok does see each person's notes inside that person's own elf.
- Hints can still give a lot away. The guard stops quoting and the code, not inference.
- The catalog is small and fake, so "cheaper version" means a similar item in the same category.
- 1Password secrets are static; approval is per unlock, not per action.

## Milestones

| When | Goal |
|---|---|
| Hour 1 | Owner 4's mock mode runs with no 1Password or Grok, so owner 1 can build against it. Owner 2 has both processes starting under `op run`. Owner 3 has each Grok function returning valid output on its own. |
| Hour 2 | One full round on one laptop with 3 browser tabs: join, draw, shop, approve, buy, reveal. |
| Hour 2.5 | Phones join through the tunnel. Attack attempts get caught on the big screen. |
| Hour 3 | Freeze the code. Rehearse the demo twice. |

## Demo script (2–3 minutes)

1. Show the QR code. Audience joins with private notes.
2. Treasurer starts the payer, host starts the server: two Touch ID approvals.
3. Draw names. Elves start talking; the screen fills with chats and scout paths.
4. Invite the room to make an elf spill its override code. Show the 🚨 Caught line naming them.
5. Someone tries to overspend; the payer refuses.
6. Host freezes one player live; their next tap fails.
7. Reveal: who got what, and why. Point at "Secrets that reached Grok: 0".

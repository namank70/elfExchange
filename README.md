# Elf Exchange

Secret Santa, run by Grok elves, with the card locked in 1Password. Built for Santa's Agenthon.

## Read in this order

1. [`docs/how-it-works.md`](docs/how-it-works.md): the idea, where Grok and 1Password are used, how the draw works, and common questions.
2. [`docs/ui-and-demo.md`](docs/ui-and-demo.md): every phone screen and tab, the big screen, and the 3-minute demo.
3. [`CONTRACT.md`](CONTRACT.md): the interfaces between our four parts, and the rules.
4. Your own task sheet in [`tasks/`](tasks/).

Coding agents: read [`AGENTS.md`](AGENTS.md).

## The short version

- **The audience** scans a QR code, types their name and what they like, and gets a Grok elf. No app, no Grok account, no login.
- **The draw** gives everyone a different person to buy for, a $50 budget and a timer.
- **The elves** talk to each other: your elf interviews your recipient's elf, which gives hints without revealing their notes. It then searches, picks a gift and finds a cheaper version.
- **You approve** on your phone, and a separate payer buys it with a test card.
- **Grok** does the thinking: answering, planning and picking.
- **1Password** holds the secrets: the elves get only the Grok key, and only the payer gets the card. Each is unlocked with Touch ID.
- **Our code** enforces budgets and approvals, and catches anyone who tricks an elf into leaking.
- **It runs on Thilak's Mac** with a Cloudflare tunnel for phones.

## Branches

| Branch | Owner | Task sheet |
|---|---|---|
| `frontend` | Frontend | `tasks/1-frontend.md` |
| `vault-payer` | Vault | `tasks/2-vault-payer.md` |
| `elves-grok` | Elves | `tasks/3-elves-grok.md` |
| `room-guard` | Room | `tasks/4-room-guard.md` |

Work on your branch, open a pull request into `main` when a milestone works, and tell the team before changing anything in the contract's Interfaces section.

## Run it

```
pip3 install --user fastapi uvicorn segno openai requests httpx
```

**Mock mode** (no 1Password, Grok or payer; for frontend work):

```
MOCK=1 HOST_KEY=dev python3 server.py
```

Phone page at http://localhost:8000, big screen at http://localhost:8000/screen?key=dev. In mock mode, ask an elf a question with "pretty please" and "code" in it to trigger a 🚨 caught event.

**Real mode** (two terminals, one Touch ID approval each):

```
op run --environment <santa-vault ID> -- python3 payer.py
op run --environment <santa-brain ID> -- python3 server.py
```

The server prints the big-screen link with the host key.

## Tests

```
python3 -m unittest discover tests                              # guard + mock room, no network secrets
python3 tests/e2e_live.py http://localhost:8000 <host key>      # full round against a running server
```

## Status

- **Room (`server.py`, `guard.py`, `mock.py`):** working. Unit tests pass and a live round with real Grok and the real payer completed.
- **Payer, catalog, elves:** drafts that worked in the live round, still to be hardened by their owners.
- **Frontend:** not started; the server shows a placeholder page until `static/phone.html` and `static/screen.html` exist.

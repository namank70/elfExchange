# Elf Exchange

Secret Santa, run by Grok elves, with the card locked in 1Password. Built for Santa's Agenthon.

- Start with [`CONTRACT.md`](CONTRACT.md): the plan, the interfaces and the rules.
- Then your own task sheet in [`tasks/`](tasks/).
- Coding agents: read [`AGENTS.md`](AGENTS.md).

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

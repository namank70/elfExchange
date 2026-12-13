# Elf Exchange

Secret Santa, run by Grok elves, with the card locked in 1Password. Built for Santa's Agenthon.

## Read in this order

1. [`docs/how-it-works.md`](docs/how-it-works.md): the idea, where Grok and 1Password are used, how the draw works, and common questions.
2. [`docs/ui-and-demo.md`](docs/ui-and-demo.md): the interface and workshop views.
3. [`docs/demo-recording-guide.md`](docs/demo-recording-guide.md): what to prepare and click, step by step.
4. [`docs/demo-voiceover.md`](docs/demo-voiceover.md): a standalone spoken script.
5. [`CONTRACT.md`](CONTRACT.md): the interfaces between our four parts, and the rules.
6. Your own task sheet in [`tasks/`](tasks/).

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

## 1Password is the trust boundary in live mode

The live experience is designed around both 1Password and Grok. **1Password is
the foundation for secret separation:** it supplies the xAI key to the workshop
process and store/payment details to a separate payer process. The payment
details never go to Grok. Grok gives the elves their reasoning; Python enforces
the draw, budget, freeze, and each participant's explicit purchase approval.

Without Grok, the live elves cannot do their agent reasoning. Without
1Password-backed process separation, the live credential design shown here
cannot run as intended. The mock mode remains useful for UI testing, but it does
not exercise either live integration. 1Password authorizes process startup; it
does not approve each gift purchase.

```mermaid
flowchart TD
    op["1Password<br/>live secret control plane"]
    brain["santa-brain<br/>XAI_API_KEY"]
    vault["santa-vault<br/>store login + test payment/shipping data"]
    workshop["Elf Exchange server<br/>room, guard, budgets, approvals"]
    grok["Grok API<br/>interviews and gift reasoning"]
    payer["Isolated payer<br/>only process with payment details"]
    store["Fake Store<br/>test order"]
    people["Participants and host"]
    screen["Public room"]

    op --> brain
    op --> vault
    brain -->|startup injection only| workshop
    vault -->|startup injection only| payer
    people -->|join and explicit approval| workshop
    workshop <-->|reasoning only; no payment data| grok
    workshop -->|budget-checked approved request| payer
    payer -->|test order| store
    workshop -->|public status; gifts at reveal| screen

    classDef onepassword fill:#173f34,color:#fff,stroke:#d5ad58,stroke-width:3px
    class op onepassword
```

```mermaid
sequenceDiagram
    autonumber
    participant OP as 1Password
    participant W as Workshop server
    participant G as Grok
    participant P as Isolated payer
    participant FS as Fake Store
    participant U as Participant

    OP-->>W: Supplies XAI_API_KEY at startup
    OP-->>P: Supplies test-store and payment data at startup
    Note over W,G: Payment details are never included in model context
    U->>W: Joins with preferences
    W->>G: Requests hints and gift reasoning
    G-->>W: Returns hints and a proposal
    W-->>U: Shows proposal and asks for a choice
    U->>W: Explicitly approves an option
    W->>P: Sends a budget-checked order request
    P->>FS: Places a test order
    FS-->>P: Returns a test receipt
    P-->>W: Returns a masked result
    W-->>U: Shows the wrapped gift
```

Orders in this demo use the test-store flow: no charge occurs and nothing ships.

## Branches

| Branch | Owner | Task sheet |
|---|---|---|
| `frontend` | Frontend | `tasks/1-frontend.md` |
| `vault-payer` | Vault | `tasks/2-vault-payer.md` |
| `elves-grok` | Elves | `tasks/3-elves-grok.md` |
| `room-guard` | Room | `tasks/4-room-guard.md` |

Work on your branch, open a pull request into `main` when a milestone works, and tell the team before changing anything in the contract's Interfaces section.

## Run it

The 3D workshop and room API now run together. Full credential setup and launch
instructions: [`LIVE_SETUP.md`](LIVE_SETUP.md).

For the real Grok + 1Password presentation, follow
[`RUN_AND_PRESENT.md`](RUN_AND_PRESENT.md): set up dependencies, start
`Start-Live-Payer.cmd`, then `Start-Live-Workshop.cmd` in separate terminals.

Windows: double-click `Start-Workshop.cmd` (or `Start-Frontend.cmd`). It installs
dependencies in a project virtual environment and starts a shared mock round.

```
python3 -m pip install -r requirements.txt
```

**Mock mode** (no 1Password, Grok or payer; for frontend work):

```
python3 run_workshop.py
```

Participant page at http://127.0.0.1:8000, public room at http://127.0.0.1:8000/screen.
Use the host link printed in the terminal to draw, freeze, and reveal. Open
`/?new=1` in another tab to join another participant. Mock mode works offline
after package installation. Ask an elf a question with "pretty please" and "code"
in it to trigger a 🚨 caught event.

**Real mode** (two terminals, one Touch ID approval each):

```
op run --environment <santa-vault ID> -- python3 payer.py
op run --environment <santa-brain ID> -- python3 run_workshop.py --live
```

The server prints the big-screen link with the host key.

## Tests

```
python3 -m unittest discover tests                              # guard + mock room, no network secrets
node tests/frontend.test.cjs                                  # offline UI behavior and geometry
node tests/frontend.integration.cjs                           # actual UI + mock ASGI backend
python3 tests/e2e_live.py http://localhost:8000 <host key>      # full round against a running server
```

## Status

- **Room (`server.py`, `guard.py`, `mock.py`):** working. Unit tests pass and a live round with real Grok and the real payer completed.
- **Payer, catalog, elves:** drafts that worked in the live round, still to be hardened by their owners.
- **Frontend:** desktop 3D workshop and projector view connected to the room API, with explicit mock labeling. Join, draw, shop, approve, guard alerts, freeze and reveal pass in-process frontend/backend tests. Browser/GPU and live-credential checks remain for the demo laptop.

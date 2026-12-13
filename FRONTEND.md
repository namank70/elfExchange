# Elf Exchange workshop UI

Desktop-first browser UI for Mac, using the team's existing player and room API. The filename `phone.html` is retained because the server already serves it at `/`; it is now a desktop workshop interface. This is a browser application, not a native macOS application.

## Files and integration

- `static/phone.html`: participant view, served at `/`.
- `static/screen.html`: public room view, served at `/screen`. Host controls appear only when `/api/screen` returns `host: true`.
- `tests/frontend.test.cjs`: offline Node.js behavior and geometry checks; no npm packages required.

Both HTML files are self-contained. No CSS/JS asset route, CDN, Three.js package, model download, or build command is required. The workshop is generated with WebGL. No payment, store, or model credentials are read by the frontend.

The latest team backend from `main` is merged into this branch. Its contract JSON shapes remain unchanged. Integration adds an `X-Elf-Exchange-Mode` response header, an offline mock catalog, explicit HTML MIME types and startup checks. The header lets the UI label simulated backend sessions accurately. See `LIVE_SETUP.md` for the complete run and credential instructions.

## Run with the team's mock backend on a Mac

From the project directory, using the latest backend:

```sh
python3 -m pip install -r requirements.txt
python3 run_workshop.py
```

Then open:

- Player: `http://localhost:8000/`
- Host: use the private `/screen?key=...` link printed in the terminal.
- Public projector display: `http://localhost:8000/screen`

On Windows, `Start-Workshop.cmd` or `Start-Frontend.cmd` sets up a project virtual environment and starts this integrated mock backend. Live mode is explicit: start the payer under `santa-vault`, then `run_workshop.py --live` under `santa-brain`. No credentials are needed for mock mode.

The frontend calls only the endpoints in Interfaces A of `CONTRACT.md`. It polls every two seconds, does not use WebSockets, preserves typed drafts across poll updates, displays server error `detail` text, and never retries a purchase automatically. The server remains authoritative for budgets, timer expiry, approvals, identities, and frozen players.

Open `/?new=1` in another tab to join as another participant on one laptop. A tab remembers its own token in session storage, and the most recent token is also saved in local storage as required by the contract. Preference notes are not persisted in browser storage.

## UI-only scene preview

To start the old frontend-only preview without backend packages, run `python preview_frontend.py --open` on Windows, or `python3 preview_frontend.py --open` on a Mac. This is separate from the integrated app. The launcher verifies both pages with a direct local HTTP check and opens them in the default browser on that same PC. It reuses an existing preview if the port is already occupied and both pages respond. Keep the original server terminal window open. The preview workshop is at `http://127.0.0.1:8765/?demo=1` and the room is at `http://127.0.0.1:8765/screen?demo=1`. This launcher binds only to localhost. If checks fail, browser reachability has not been established.

Append `?demo=1` to either page. This explicitly opts into a client-side simulated room, with a permanent preview notice. It makes **zero** backend/model/payment requests and is not evidence of a completed live round. Live mode never silently switches to sample data.

- `/?demo=1`: shopping scene with a simulated participant.
- `/?demo=1&stage=join`: join form preview.
- `/?demo=1&stage=lobby`: waiting-room preview.
- `/screen?demo=1`: room preview, with simulated host controls.

The preview controls below the action panel can show a proposal, a caught event, a reveal, or reset the round. “Send my elf” also runs the simulated interview/proposal sequence. Scene controls include camera presets, dragging to adjust the view, optional gentle camera drift, motion pause, and a Santa visit. Reduced-motion preferences are respected. If WebGL is unavailable, the game controls stay usable.

The local launcher serves cached HTML bytes directly, without Windows MIME-type/registry discovery or general directory access. Restart it after changing the HTML files. It prints `REQUEST` and `SERVED` lines (without query strings) so a connection timeout can be distinguished from page handling. `python -m unittest discover -s tests -p test_frontend_preview.py -v` checks the HTTP handlers without requiring network sockets.

## Privacy and presentation

- Private player responses stay on the participant page. The public room view never requests `/api/me` and displays gift contents/pairings only after `state` becomes `reveal`.
- All audience and API text is escaped or inserted as text, including player names, gift titles, replies, reasons, and errors.
- Elf speech bubbles use actual player log lines or `/api/ask` responses. There is no extra model call or invented live dialogue. Preview dialogue is explicitly simulated.
- Wrapped parcels in the 3D scene are decorative, not representations of secret product contents. The counters reflect API state.
- The security counters are reported by the server; the frontend does not independently audit whether secrets reached Grok.
- 1Password supplies credentials to the separate backend processes. It does not approve each player's purchase. These are the team's server-side Grok agents, not personal Grok Bot accounts.
- Orders remain test orders: no charge and nothing ships.

## Validation and remaining checks

```sh
node tests/frontend.test.cjs
node tests/frontend.integration.cjs
python3 -m unittest discover -s tests -v
```

The offline tests exercise API request shapes, successful/refused purchases, cheaper alternatives, frozen/expired states, escaping, public-display privacy, input retention, invalid sessions, preview isolation, finite geometry, and reduced motion.

The actual inline UI code also passes a three-player round against the actual FastAPI mock backend through an in-process ASGI transport: join → draw → shop → approve → guard alert → freeze → reveal. `--socket-free` on the Node integration command supports restricted Windows environments that block asyncio's internal socketpair; the special event loop is used only by tests and refuses socket I/O.

Browser preview access was blocked in the development session. A rendered browser inspection, localhost connectivity and real Safari/Chrome GPU performance check are still required. Offline geometry and ASGI checks are not browser rendering/networking tests. Test the live backend on the demo laptop after the separate 1Password environments are configured.

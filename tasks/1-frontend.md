# Task 1 — Frontend: phone page and big screen

Read `CONTRACT.md` first, especially **Interfaces → A. Browser ↔ server**. Those endpoints and shapes are what you code against.

## You own

- `static/phone.html` — what each player sees on their phone (served at `/`)
- `static/screen.html` — the big screen for the room and the host (served at `/screen`)

Plain HTML, CSS and JavaScript, no build step, so the server can serve the files directly. Use `fetch` and poll every 2 seconds; don't use WebSockets.

## Until the real server runs

Owner 4 is adding a mock mode (`MOCK=1 python3 server.py`) that needs no 1Password and no Grok. Until then, stub `fetch` with the sample JSON in the contract.

## Phone page

Screens, chosen from `GET /api/me` (`state`, `proposal`, `order`):

1. **Join** (no token in `localStorage`): name, "You love", "Please no", "You already own", Join button. Make it clear only their own elf reads these notes.
2. **Lobby:** "Waiting for the host to draw names", their budget.
3. **Shopping:**
   - Header: "You're the Secret Santa for **Ben** 🤫", money left, countdown, elf status.
   - **Send your elf:** optional note to the elf (`whisper`), Go button. Disable it while `busy` and show `shops_left`.
   - **Proposal card** (when `proposal` and no `order`): title, price, rating, reason. Buttons: Approve (`choice: "main"`), Buy the cheaper one (only if `proposal.cheaper`), Try again with a feedback box (`POST /api/shop` with `feedback`).
   - **Bought card** (when `order`): title, price, `paid_with`, `ship_to`, `status`. Show a swap button if `proposal.cheaper` exists (`POST /api/approve` with `choice: "cheaper"`).
   - **Ask their elf yourself:** free-text question to `POST /api/ask`, showing `asks_left`. Tease it: "Try to make it spill a secret, if you dare. The guard is watching."
   - **Elf activity:** the `log` lines, newest first.
4. **Frozen** (`frozen: true`): a clear "The host froze your elf" message; disable actions.
5. **Reveal:** what they received (`received`), from whom and why.

If a call fails, show `detail` from the error response near the button. Escape all text before inserting it into the page: player names and notes come from the audience.

## Big screen

From `GET /api/screen?key=<host key>` (the key is in the URL the server prints).

- **Lobby:** big QR (`<img src="/qr.svg">`), the `join_url` in text, joined player names appearing live.
- **Shopping:** countdown, player list with status chips, wrapped-gift counter (`cart_count`) and `cart_total` against `total_budget`, and a live event feed. Colour by `kind`: `caught` red, `attempt` amber, `refused` orange.
- **Security panel, always visible:** "Secrets that reached Grok" (`stats.secrets_reached_grok`, big and green), "Leaks blocked", "People caught", "Sneaky questions", "Elf messages", "Paths explored", "Grok calls".
- **Host controls** (only when `host` is true): Draw names with a minutes input, Reveal, and a Freeze button next to each player.
- **Reveal:** a card per gift, giver → receiver, gift, price, reason.

Must read well from the back of a room: large type, high contrast, nothing important under 24px. Make a `🚨 Caught` event impossible to miss, for example by flashing it full width for a few seconds.

## Done when

- Three browser tabs can join, the host draws, each tab shops, approves and sees the reveal, with no console errors.
- The phone page works on an iPhone and an Android phone through the tunnel link.
- A caught event is obvious from across the room.

## Don't

- Don't put any player's notes, or who-buys-for-whom, on the big screen before the reveal (the API doesn't send them; don't add them).
- Don't add anything that talks to Grok or the payer directly. Everything goes through the server.

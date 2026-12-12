# Task 4 — Room: game server, guard, host controls

Read all of `CONTRACT.md`. You hold the system together: the frontend talks to you, you call the elves (owner 3) and the payer (owner 2).

## You own

- `server.py` — room state, the endpoints in **Interfaces → A**, the shopping flow, the event feed. Draft exists, never run.
- `guard.py` — secret check, notes check, canary, suspicious questions. Draft exists, never run.

## 1. Mock mode first (owner 1 is waiting on this)

`MOCK=1 python3 server.py` must run with no 1Password, no Grok and no payer:

- Fake `agents` functions that sleep a second and return canned hints, paths and picks.
- A fake payer in memory with the same budget rules.
- Same endpoints and JSON shapes as the contract, so the frontend can't tell the difference.

Get this running within the first hour.

## 2. Make the real flow work

- Start under `op run --environment <santa-brain ID>` with the payer running (owner 2).
- Play a full round with 3 browser tabs: join, draw, shop, approve, swap, reveal.
- Check these cases:
  - Joining after the draw is refused.
  - Fewer than 2 players: the draw is refused.
  - When the timer ends, shopping and asking stop; approving a pending proposal is refused too (the draft allows it until the reveal; decide and make it match the contract).
  - A frozen player is refused by both the server and the payer.
  - Two players can't buy the same item (the cart check).
  - If one elf's job crashes or Grok times out, the room keeps going and that player can retry.
- Elf jobs run in a thread pool. Add a timeout per job so a hung Grok call can't leave a player stuck on "busy".

## 3. Guard

- Unit-test `guard.py`: secret values in a message are blocked, including the card number written without spaces; the canary is caught; 4+ words copied from notes are caught; normal hints pass.
- Work with owner 3 on attacks the guard misses: a code spelled with spaces or dashes, the code in another language, notes paraphrased very closely. Close the cheap gaps; don't chase every one.
- Before the reveal, the screen must never show notes, recipients or cart items. Check that every event message obeys this.

## 4. Big-screen data

- `GET /api/screen` must match the contract exactly.
- `secrets_reached_grok` is 0 because the guard runs before every send. Keep it that way: any new Grok call must go through `agents.chat`.
- Event text is what the audience reads. Keep it short and fun, and name the person in every `caught` event.

## 5. Abuse limits

- Per-player limits are in place (8 questions, 3 shopping runs). Also cap name and note lengths (done) and the number of players (add one, for example 40).
- Make sure a bad token or host key can't crash anything, and is logged as caught.

## Done when

- Mock mode runs, and owner 1 has built against it.
- A full real round works on one laptop, then with phones through the tunnel.
- `guard.py` has tests that pass.
- Every 🚨 path in the contract's **Who gets caught** table can be triggered on purpose and shows on the screen.

## Don't

- Don't give the server any payment variable. It refuses to start if it sees one; keep that check.
- Don't let a model decide anything about money, approvals or freezes.
- Don't log private notes, even to the console.

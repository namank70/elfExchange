# Task 2 — Vault: 1Password, payer, catalog, tunnel

Read `CONTRACT.md` first, especially **Where 1Password fits**, **Interfaces → B** and **Interfaces → C (`store.py`)**.

## You own

- `payer.py` — the only process that holds the card. Draft exists, never run.
- `store.py` — the catalog. Draft exists, never run.
- `run/` — start scripts (new).
- `README.md` — how to run the demo (new).
- The 1Password setup and the tunnel on demo day.

## 1. 1Password Environments

- On Thilak's account, `santa-brain` and `santa-vault` already exist (IDs in the contract). Check in the 1Password app that the variable names match the contract exactly.
- On your own account, if you're testing on your laptop: create both Environments in the app (Developer > Environments) with the same names and variables. Use the test values from the starter doc and your own xAI key. Don't copy values through the CLI with `--reveal`.
- Confirm `op run --environment <ID> -- python3 -c "import os; print(sorted(k for k in os.environ if k.isupper()))"` lists the right names under each Environment, and that `santa-brain` has no payment variables.

## 2. Payer

- Start it: `op run --environment <santa-vault ID> -- python3 payer.py`. It must listen on `127.0.0.1:8001` only.
- Test every endpoint in the contract with `curl`, including the errors: over budget (402), frozen (403), unknown product (404), second buy (409), swap that fails restores the old gift.
- Test both stores: a `fs-` product goes to Fake Store `POST /carts`; a `dj-` product goes to DummyJSON `POST /carts/add`.
- Make sure nothing secret ends up in an error message or log, including store responses.
- Check that two buys at the same moment can't both pass the budget check (the ledger is locked; prove it).

## 3. Catalog

- `store.py` loads Fake Store (20) and DummyJSON (194) once and prefixes ids `fs-` and `dj-`.
- Improve `search` so simple words find sensible gifts (try: jacket, coffee, headphones, book, perfume, watch, skincare, backpack). Some DummyJSON categories (groceries, vehicles, motorcycles) make silly gifts; consider leaving them out.
- Tune `cheaper` so the deal hunter finds real alternatives in common categories without suggesting junk.
- If a store API is down, the payer and server should fail with a clear message, not a stack trace. Consider caching the catalog to `catalog_cache.json` (public data only) so the demo survives bad venue wifi.

## 4. Tunnel and QR

- `cloudflared` is installed on Thilak's Mac. Run `cloudflared tunnel --url http://localhost:8000` and pass the printed URL to the server as `PUBLIC_URL` (not a secret).
- Test on a real phone over mobile data, not venue wifi.
- Never tunnel port 8001.

## 5. Run scripts and README

- `run/payer.sh` and `run/server.sh`: take the Environment ID as an argument or a non-secret variable, start the process under `op run`.
- `run/tunnel.sh`: starts the tunnel and prints the URL.
- `README.md`: install (`pip3 install --user fastapi uvicorn segno openai requests`), the order to start things (payer, tunnel, server), where the host key appears, how to reset between rounds (restart both).

## Done when

- Both processes start under `op run` with a Touch ID approval each.
- All payer endpoints behave as the contract says, including every error.
- A phone on mobile data opens the join page through the tunnel link.
- `grep -rn --include="*.py" "4242\|m38rmF\|xai-" .` finds nothing in the code.

## Don't

- Don't import `openai` (or anything that pulls it in) from `payer.py` or `store.py`.
- Don't let the server set or raise budgets.
- Don't print secret values, even while debugging.

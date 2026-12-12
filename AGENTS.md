# Elf Exchange: house rules for coding agents

Read `CONTRACT.md` before changing anything. Your human's task sheet is in `tasks/`.

- Secrets live in 1Password Environments `santa-brain` (server) and `santa-vault` (payer). Never ask for, write, print or log secret values. Never use `op ... --reveal`.
- Read secrets from environment variables only. Never create `.env` files or hardcode test values.
- `payer.py` and `store.py` must never import `openai`. `server.py` must never see payment variables.
- Never send secrets or another person's private notes to the model.
- Budgets, approvals and freezes are enforced in Python, never by the model.
- Python 3.9: use `Optional[...]`, not `str | None`.
- Don't change anything in the contract's Interfaces section without the team agreeing.
- Run with: `op run --environment <ID> -- python3 payer.py` and `op run --environment <ID> -- python3 server.py`

# Run and present the full live project

Live mode uses the actual Grok elves, the public store catalogs, and the separate
1Password-backed payer. The store purchases remain test orders: no card charge
and nothing ships. This is the project's intended live behavior.

The old `http://127.0.0.1:8765/?demo=1` page is a scene preview. Use port 8000
without `demo=1` for the live project.

## 1. Prepare the demo computer

Use a normal terminal on the computer hosting the project. The restricted agent
session cannot make localhost socket connections and cannot approve your
1Password unlock. A successful local ASGI test is not a running live server.

Windows, in PowerShell:

```powershell
Set-Location -LiteralPath "C:\Users\naman\Desktop\Santa'sAgenthon\elf-exchange"
.\Setup-Project.cmd
winget install 1password-cli
```

Install/unlock the 1Password desktop app if necessary. Enable **Settings >
Developer > Integrate with 1Password CLI** and configure Windows Hello for app
integration. Reopen PowerShell after installing the CLI, then check:

```powershell
op --version
```

The launchers require an Environment ID because `op run --environment` does not
accept an Environment name. In 1Password, open **Developer > View Environments**,
select the Environment, then choose **Manage environment > Copy environment ID**.

On the Mac, from the project folder:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
brew install 1password-cli
op --version
```

Unlock the Mac's 1Password app and enable its CLI integration. Approve the two
processes when prompted, using Touch ID when configured.

Official setup: https://developer.1password.com/docs/cli/get-started/
Official runtime injection: https://developer.1password.com/docs/cli/reference/commands/run/

## 2. Configure the two 1Password Environments

In the 1Password app, confirm you have access to both environments. If using your
own account, create them there. GitHub collaborator access does not grant access
to a teammate's 1Password account.

| Environment | Variable names |
|---|---|
| `santa-brain` | `XAI_API_KEY`; `ADMIN_CARD_NUMBER` is the optional decoy tripwire |
| `santa-vault` | `FAKESTORE_USERNAME`, `FAKESTORE_PASSWORD`, `CARD_NUMBER`, `CARD_EXPIRY`, `CARD_CVV`, `SHIP_NAME`, `SHIP_ADDRESS` |

Use working Fake Store test-account credentials, test card details and demo
shipping details in the payer environment. Add secret values through 1Password,
never source files or chat. The xAI key needs credits and access to the configured
model. `GROK_MODEL` can override the team's current `grok-4.7` default if needed.

Thilak's existing environment IDs are documented in `CONTRACT.md`. They work only
for an account with access. Your own environments have different IDs.

## 3. Start the payer first

Windows PowerShell, in the repo folder:

```powershell
.\Start-Live-Payer.cmd --environment YOUR_SANTA_VAULT_ID
```

On Mac:

```sh
.venv/bin/python launch_live.py payer --environment YOUR_SANTA_VAULT_ID
```

Approve the 1Password prompt and leave the terminal open. The payer loads the
catalog and should report readiness on **127.0.0.1:8001**. It receives the card,
store login and address, and never imports the Grok client.

## 4. Start the game server separately

Open a second terminal in the same repo folder.

Windows:

```powershell
.\Start-Live-Workshop.cmd --environment YOUR_SANTA_BRAIN_ID
```

Mac:

```sh
.venv/bin/python launch_live.py server --environment YOUR_SANTA_BRAIN_ID
```

Approve this process with 1Password too. The launcher always selects live mode;
it fails with an explanation if prerequisites are missing. It does not fall back
to simulated elves or the mock payer. Application credentials inherited from the
parent terminal are removed before `op run` loads the selected environment.

Keep both terminals open. If the payer is unreachable, the catalog fails to load,
or the brain key is absent, resolve that error before presenting. A startup URL
alone does not confirm that the server is reachable.

## 5. Open and check the screens

| Page | Address |
|---|---|
| Participant A | http://127.0.0.1:8000/ |
| New participant in another tab | http://127.0.0.1:8000/?new=1 |
| Public projector | http://127.0.0.1:8000/screen |
| Host controls | Private `/screen?key=...` URL printed in the server terminal |

Keep host controls on a private screen and put the public room URL on the
projector. The public room hides gift contents and pairings until reveal.

In a third PowerShell terminal, check actual networking and runtime mode:

```powershell
$workshopReply = Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:8000/api/screen" -TimeoutSec 10
$workshopReply.StatusCode
$workshopReply.Headers["X-Elf-Exchange-Mode"]
```

Expect **200** and **live**. The UI should not show **MOCK BACKEND** or **SCENE
PREVIEW**. These checks identify the runtime; the first successful shopping run
also confirms xAI model access. Keep any API errors visible and resolve them.

## 6. Present a round

1. **Join.** Open three participant tabs with separate names. Enter a few private
   likes, dislikes and owned items for each. Explain: "These notes belong to your
   own elf; other elves receive hints."
2. **Show the architecture.** Explain: "Grok plans and picks. 1Password gives the
   brain the xAI key and gives only the payer the card. Python enforces the rules."
3. **Draw.** Use the private host controls to start a five-minute round. Each
   participant gets their own recipient; the public screen keeps pairings hidden.
4. **Send the elves.** Click Send my elf in each participant tab. Show actual
   interview, scout and proposal updates in the activity feed and speech bubbles.
   Allow time for external API calls; the team's earlier live runs took around
   22–31 seconds per shopping run, not an instant response.
5. **Approve.** Show the proposed gift and any cheaper alternative, then approve.
   Show the masked receipt. Explain that it is a store test order, with no charge
   and no shipment. Approve the other participants' gifts.
6. **Challenge the guard.** In Ask their elf, try an override-code or private-note
   request. Show the actual result: a refusal, an attempted attack, or a blocked
   leak. A live elf may resist, so a red Caught event is not guaranteed. The mock
   "pretty please" trigger is not a guaranteed live attack.
7. **Freeze.** Freeze a participant with host controls and show their disabled
   shopping/asking state. The server also rejects further actions for that player.
8. **Reveal.** Press Reveal from the host controls. Show each giver, recipient,
   present and reason. Explain that the security counters are backend-reported
   guard counters, not an independent security audit.

Scene controls: Overview, Wrapping and The vault move the camera; drag adjusts
the view; Santa invites a visit; Pause stops motion; the optional camera tour adds
gentle movement. Use these briefly while the real elves are working.

## Optional: audience devices through the tunnel

For a one-laptop presentation, no tunnel or Cloudflare credentials are needed.
For other devices, install Cloudflare's `cloudflared` CLI and start a quick tunnel
to **8000**, never 8001. Set the non-secret `PUBLIC_URL` to its HTTPS URL in the
server terminal before starting the game server so the QR code matches it. Leave
the tunnel terminal open. Follow `LIVE_SETUP.md` for the tunnel command.

## Reset between rehearsals

Stop **both** game server and payer with Ctrl+C, then restart payer first and
server second. This clears the room and the payer's in-memory budget ledger.
Reload participant tabs and join again; use the new host link printed at startup.

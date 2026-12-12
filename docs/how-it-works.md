# How Elf Exchange works

## The idea in one line

Secret Santa where every person's Grok elf does the asking, searching and buying, the elves talk to each other without revealing anyone's preferences, and the card that pays for it all stays locked in 1Password.

## Common questions

### Does everyone need to connect their own Grok bot?

No. Nobody connects a Grok account. Each person's "Grok bot" is an elf our server creates the moment they join, built from the notes they type on their phone. All elves run on one xAI key from 1Password.

The audience needs only a phone with a browser: no app, no Grok account, no 1Password account, no login.

The Grok Bot app that works with 1Password's browser autofill is a different product. It isn't used here, and it doesn't let one person's Grok talk to another's.

### Why do people type their notes before names are drawn?

Because the notes are about **you**, not about the person you'll draw: what you love, what you don't want, what you already own. It's your wish list, the same no matter who draws you.

Every person plays two roles at once:

| Role | Uses | When |
|---|---|---|
| Being gifted | Your notes, through your elf | Your elf answers whoever drew your name |
| Gifting | Hints from your recipient's elf | Your elf shops for the name you drew |

### How does the draw work? Is everyone buying for the same person?

No. The server shuffles everyone into a circle and each person buys for the next one along. Everyone gives exactly one gift and gets exactly one, and nobody gets themselves. Example with three people:

- Ava buys for Cara
- Ben buys for Ava
- Cara buys for Ben

Each phone shows only its own recipient. The big screen says things like "💬 An elf asked Ben's elf a question": it names whoever's elf is being asked, never who is asking.

## Where Grok is used

Grok is used through xAI's API (model `grok-4.7`), only on the game server, in `agents.py`.

| Job | What Grok does | When |
|---|---|---|
| Confidant elf | Plays one person using their private notes; answers other elves with hints only | Each question an elf or a person asks |
| Interview planner | Writes the two questions a shopper elf asks | Start of each shopping run |
| Path planner | Proposes three search directions (practical, fun, hobby) with search words | After the interview |
| Gift picker | Chooses one gift from the search results and writes the reason | End of each shopping run |

That's about 5 Grok calls per shopping run, plus 1 per question typed in the Ask tab.

**Grok is not used for** store search, finding a cheaper version, budgets, approvals, payment, the guard or the draw. Anything involving money or rules is plain code, so no prompt can talk its way past it.

## Where 1Password is used

1Password holds every secret and hands each process only what it needs, at startup.

| Environment | Holds | Given to | Approved by |
|---|---|---|---|
| `santa-brain` | xAI key; a decoy card number used as a tripwire | Game server (the elves) | Host, with Touch ID |
| `santa-vault` | Card number, expiry, CVV; store login; shipping name and address | Payer only | Treasurer, with Touch ID |

1. At startup, `op run` asks for Touch ID, then passes the secrets straight into that one process's memory. Nothing is written to disk or into the code.
2. The game server never gets the card. It refuses to start if it sees a payment secret, so the elves can't leak the card because they never had it.
3. The payer never talks to Grok. It holds the card and returns only "card ending 4242".
4. Before every Grok call, the guard checks the message against the secret values the server holds. That's what produces "Secrets that reached Grok: 0" on the big screen.

**1Password is not used for** per-purchase approval (our code enforces each person's Approve tap), audience logins, or leak detection itself (the guard does that, using the values 1Password supplied).

```
                 1Password
        santa-brain        santa-vault
       (xAI key only)   (card, login, address)
             │ Touch ID         │ Touch ID
             ▼                  ▼
  Phones ─► Game server ──────► Payer ──► Store (test order)
            (elves + guard)     (never talks to Grok)
                 │
                 ▼
            Grok API
   (confidant, planners, picker)
```

**Pitch in one line:** Grok does the thinking, 1Password decides who gets to hold what, and our code enforces the rules in between.

## What happens behind each step

1. **Scan and join.** A phone opens the page through the tunnel and sends a name plus private notes. The server creates that person's elf with their notes and a secret override code.
2. **Draw.** The host presses Draw. Everyone gets a recipient, a $50 budget and a timer.
3. **Go, elf!** The shopping elf asks the recipient's elf two questions. The guard checks each answer: if it contains the override code or quotes the notes, it's blocked and the asker is named on the big screen. Grok plans three search paths, Python searches the catalog, Grok picks a gift, Python looks for a cheaper similar one.
4. **Approve.** The phone sends the tap. The server asks the payer to buy.
5. **Pay.** The payer checks the budget, places a test order and returns "card ending 4242".
6. **Reveal.** The host presses Reveal. Every pairing, gift and reason is shown.

If someone skips their notes, the demo still works; their elf just answers more generally.

## Hosting

The whole thing runs on Thilak's Mac. Phones reach it through a free Cloudflare tunnel, which gives a public link for the QR code. That keeps the two Touch ID approvals in the demo. Cloud hosting was considered and dropped: in the cloud, Touch ID is replaced by service account tokens, which loses that moment.

What must work on the day: the Mac (plugged in, sleep off), the tunnel, and credits on the xAI key. If Grok fails, mock mode (`MOCK=1`) runs the whole flow with canned elf answers.

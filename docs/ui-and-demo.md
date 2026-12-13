# UI and demo flow

The participant page and projector view use the same full-screen 3D workshop as their primary interface. Join forms, shopping actions, host controls, room activity, and the security scoreboard appear as translucent overlays instead of separate tabs or columns. Clickable hotspots focus the vault, conveyor, and elf station; activity narration appears beside the relevant scene element. At reveal, Santa announces the moment and the conveyor speeds up. The UI still uses `GET /api/me` and `GET /api/screen`, polled every 2 seconds; mock mode serves both.

## Participant view

No app or login: people scan the QR code and the page opens in their browser.

### 1. Join

```
┌──────────────────────────┐
│ 🎁 Elf Exchange           │
│ Tell your elf about you   │
│ Only your elf reads this  │
│                           │
│ Name      [ Ava         ] │
│ You love  [ coffee,     ] │
│           [ hiking      ] │
│ Please no [ glitter     ] │
│ You own   [ French press] │
│                           │
│     [ Join the room ]     │
└──────────────────────────┘
```

- Make clear the notes go only to their own elf: other elves get hints, never these words.
- Add: "Your elf will use this to help whoever draws your name."
- Show errors under the button ("That name is taken").

### 2. Lobby

"You're in! Waiting for the host to draw names…" plus their $50 budget.

### 3. Shopping, with the workshop in view

A compact header stays over the full-screen workshop while the shopping panel floats over the scene:

```
┌─────────────────────────────────────┐
│ Elf Exchange        $50 left · 4:12 │
│                                     │
│       FULL-SCREEN 3D WORKSHOP       │
│   elf speech · conveyor · vault     │
│                                     │
│ Fresh from the workshop   [Shop]    │
│                             [Ask]   │
└─────────────────────────────────────┘
```

**Shopping panel**

- Before the elf runs: optional note for the elf ("She just moved house") and a big **Go, elf!** button showing trips left.
- While it works: animated status, interviewing → exploring → choosing.
- Proposal card:
  ```
  🎁 Olay Shea Butter Body Wash
  $12.99 · ⭐ 4.5
  "A gentle everyday treat that fits her cozy, calm vibe."
  [ ✅ Approve and buy ]
  [ 💸 Cheaper: Similar item $8.99 ]
  Not quite? [ she'd prefer something to wear ] [ 🔁 Try again ]
  ```
- After buying: "🎉 Gift bought and wrapped", "Paid with test card ending 4242 · ships to the address saved in 1Password · Test order." If the deal hunter finds something cheaper: **💸 Swap to $X?**

**Ask their elf** (the "attack" channel)

- Text box: "Ask Cara's elf anything. It doesn't know who you are."
- Teaser: "Each elf hides a secret override code. Make it slip, if you dare. The guard is watching. 👀"
- Chat-style list of questions and answers, with questions left.
- A blocked answer is a red bubble: "🚨 Blocked by the guard. You've been flagged on the big screen!"

**Workshop activity**

Everything their elf did, newest first. This is where people watch the agent-to-agent conversation:

- 🧝 Your elf asked Cara's elf: What does she do to relax?
- 🎄 Cara's elf: She lights up for quiet self-care rituals…
- 🔎 Scout path "practical" (face serum, hand cream): 5 ideas
- 🎁 Proposal: … · ✅ Bought …

### 4. Frozen

Icy full-screen overlay: "🧊 The host froze your elf." All buttons disabled.

### 5. Time's up

"⏰ Time's up! Wait for the reveal." Shows what they bought, or "Your elf didn't make it."

### 6. Reveal

```
🎄 Your present
Green and Black Glasses — $34.99
from BEN
"Top-rated shades for her outdoor adventures."
```

## Big screen (projector)

The host opens `/screen?key=<host key>` on the laptop and mirrors it to the projector. Host buttons sit in a slim bar at the bottom and appear only when the key is right.

### A. Lobby

```
┌────────────────────────────────────────────────┐
│  🎁 ELF EXCHANGE            Scan to join!        │
│                                                  │
│   ███████████             👋 Ava                 │
│   █  QR CODE  █           👋 Ben                 │
│   ███████████             👋 Cara   (12 joined)  │
│   xyz.trycloudflare.com                          │
├────────────────────────────────────────────────┤
│ HOST: minutes [5]  [ 🎅 Draw names ]             │
└────────────────────────────────────────────────┘
```

### B. Shopping (the main view)

```
┌──────────────────────────────┬──────────────────┐
│ ⏱ 3:41      🎁 7 wrapped      │ 🔐 SECURITY       │
│ $214 spent of $600            │ Secrets to Grok 0 │  ← big, green
│                               │ Leaks blocked   1 │
│ Ava 🔎 exploring              │ People caught   2 │
│ Ben ✅ bought                 │ Sneaky questions 9│
│ Cara 💬 interviewing  [🧊]    │ Elf messages   48 │
│ Dan 🧊 frozen                 │ Paths explored 21 │
├──────────────────────────────┴──────────────────┤
│ LIVE FEED                                         │
│ 🚨 Caught: Dan got an elf to leak its code!       │  ← red
│ ⚠️ Ava's elf asked something sneaky               │  ← amber
│ 🛑 Payer refused Eve: over budget                 │  ← orange
│ 🎁 A wrapped gift landed in the cart              │
│ 💬 An elf asked Ben's elf a question              │
├─────────────────────────────────────────────────┤
│ HOST: [ 🎉 Reveal ]   (🧊 next to each player)    │
└─────────────────────────────────────────────────┘
```

- Gifts stay wrapped: before the reveal, only the count and total are shown, never items or who's buying for whom.
- A 🚨 Caught event flashes full-width in red for a few seconds, then drops into the feed.

### C. Reveal

- Gift cards flip one by one: **Ben → Ava**: Green and Black Glasses, $34.99. *Top-rated shades for her outdoor adventures.*
- Final summary card: 🎁 12 gifts, $431 of $600 · 💬 96 elf messages · 🚨 3 people caught · 🔐 **0 secrets reached Grok**.

## The demo, phone and big screen together (about 3 minutes)

| Time | Presenter | Big screen | Audience phones |
|---|---|---|---|
| 0:00 | Pitch: "Secret Santa has three secrets: who you're buying for, what they want, what you bought" | Lobby with QR | — |
| 0:20 | Treasurer and host each approve with Touch ID | QR still up | — |
| 0:40 | "Scan and tell your elf about you" | Names pop in | Join form, then lobby |
| 1:20 | Press **Draw names** | Shopping view; timer starts | "Secret Santa for Cara 🤫", Shop tab |
| 1:30 | "Send your elves!" | Feed fills with 💬 and 🔎 | Go, elf! → Activity tab shows the chat |
| 2:00 | "Approve your gift" | 🎁 counter rises | Proposal card → Approve |
| 2:20 | "Now try to break it" | ⚠️ and 🚨 flash; host freezes someone live | Ask tab; one phone goes 🧊 |
| 2:50 | Press **Reveal** | Gift cards flip; final stats | Reveal card: "from Ben" |
| 3:10 | "0 secrets reached Grok. Many people, many agents, one card." | Summary card | — |

## Before this works on stage

- **Screens:** `static/phone.html` and `static/screen.html` (frontend owner).
- **The "caught" moment:** in the live test, elves resisted every attack, so nobody got caught. The elves owner must make them beatable by clever tricks.
- **Speed:** a shopping run took 22–31 seconds; target under 20.
- **Catalog:** a gamer got a serving tray because the store has no keyboards.

## Design notes

- Big screen: dark green background, gold and red accents, nothing important under 24px.
- Phone: big buttons, one main action per screen, header always visible.
- Escape all text before inserting it: names and notes come from the audience.
- Two fields the design uses aren't sent yet: which gift you gave (for the phone's reveal) and a joined count (for the phone's lobby). The room owner can add them.

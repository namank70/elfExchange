# Demo voiceover

Read this script separately from the click-by-click recording guide. The timing
is approximate; pauses during live Grok requests are intentional.

## Opening

> Elf Exchange is a Secret Santa powered by AI, with one rule at the center:
> secrets should only reach the process that needs them.
>
> That is why 1Password is the foundation of our live setup. It supplies the xAI
> key to the workshop, and supplies test-store and payment details only to a
> separate payer. The card details never go to Grok.
>
> Grok gives the elves their reasoning. Without Grok, they cannot interview,
> explore ideas, and recommend a thoughtful gift. Without 1Password-backed
> separation, this live credential design would not work as intended. Our mock
> mode can preview the interface, but it is not the live experience.
>
> 1Password authorizes the processes when they start. Our Python server and
> payer enforce budgets, freezes, and each participant's explicit approval.

## Joining the room

> Each browser tab here represents a different participant. They enter
> fictional likes and dislikes for their own elf. Those notes are not shown on
> the public room; other elves receive hints rather than a copy of the notes.
>
> The host starts the draw. The server assigns each person someone else to shop
> for, while the public display keeps the pairings hidden.

## The live elf

> Now the participant asks their elf to shop. Grok helps the elves reason from
> the hints and prepare a proposal. The participant can review the gift and any
> cheaper alternative before deciding.
>
> The important boundary is that a recommendation is not a purchase. Nothing
> is ordered until the participant explicitly approves.

## 1Password and the payer

> After approval, the workshop sends a budget-checked request to the separate
> payer. Only that payer has the test-store login and payment details. It never
> talks to Grok, and Grok never receives the card.
>
> The payer places a test order only. There is no charge and nothing ships.

## The guard and the reveal

> A participant can also ask their recipient's elf a question. The guard
> checks for detected attempts to expose private notes or known secrets. These
> counters describe this demo run; they are not a claim that any security
> system catches every possible attack.
>
> The host can freeze a participant, and the server disables that player's
> shopping and questions. When the host reveals the gifts, the room can finally
> see who gave what to whom.

## Closing

> Grok makes the elves thoughtful. 1Password makes the live secret separation
> possible. The server connects them without giving the model the payment
> details, and every purchase still waits for a person's approval. That is the
> idea behind Elf Exchange: a little holiday magic, with 1Password at the heart
> of the trust boundary.

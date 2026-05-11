# WhatsApp Lead Triage Prototype

Tiny static prototype for triaging five messy WhatsApp-style inbound lead messages.

## Run

Open `index.html` in a browser. No install, build step, server, or API key is required.

Or run the Python CLI:

```bash
python3 triage.py
```

To analyze your own five messages, create a text file with one message per line:

```bash
python3 triage.py messages.txt
python3 triage.py messages.txt --json
```

## What It Outputs

For each inbound message, the app returns:

- lead category
- urgency
- suggested next action
- draft human reply
- short explanation of the decision

## AI vs Deterministic Logic

Deterministic logic is better for:

- urgency flags from explicit terms like `urgent`, `today`, `tomorrow`, and `no rush`
- category routing from auditable keyword rules
- compliance actions such as opt-out handling
- simple count limits and data minimization

AI is better for:

- turning messy inbound text into a polite human-sounding draft
- smoothing tone across different categories
- summarizing ambiguous context when the message is not cleanly structured

This prototype uses local `aiAssistedReply()` / `ai_assisted_reply()` functions as mock AI layers. In production, those functions could call an LLM, but the deterministic classifier should still guard routing, opt-out handling, and urgency escalation.

## Tradeoffs

- Keyword rules are transparent and easy to audit, but brittle with unusual phrasing.
- A real LLM would improve nuance, but adds latency, cost, prompt-injection risk, and privacy obligations.
- The app limits analysis to five newline-separated messages to match the brief and keep the demo focused.
- There is no persistence; refreshing the page resets state.

## Security Notes

- No message data leaves the browser or CLI process in this prototype.
- No API keys are stored client-side.
- Production usage should redact sensitive identifiers before AI calls where possible.
- Opt-out messages should be handled deterministically and logged in a compliant system.
- Human review is recommended before sending AI-drafted replies.

## Submission

Use the generated `whatsapp-lead-triage.zip` file for upload, or push this folder to GitHub.

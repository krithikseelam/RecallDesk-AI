# RecallDesk AI — Persistent-Memory Customer Support Agent

A hackathon MVP demonstrating how a support agent can recall customer history, respond with context, and retain new interactions for future conversations.

## What it demonstrates

- **Recall:** searches the customer's previous support memories before answering.
- **Respond:** uses recalled context to produce a relevant support response (Groq when configured).
- **Retain:** stores the current exchange in Hindsight for future conversations.
- **Customer separation:** each customer receives a separate Hindsight memory bank.

## Tech stack

- Frontend: HTML, CSS, vanilla JavaScript
- Backend: Python + Flask
- Memory: Hindsight Cloud (`hindsight-client`)
- LLM: Groq Python SDK

## Requirements

- Python 3.10+
- Hindsight Cloud account and API key
- Groq API key (recommended for AI-generated responses)

## Setup — Windows / VS Code

1. Extract the ZIP and open the `RecallDesk-AI` folder in VS Code.
2. Open Terminal → New Terminal.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```

   If PowerShell blocks activation, use:

   ```powershell
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```

4. Install packages:

   ```powershell
   pip install -r requirements.txt
   ```

5. Copy `.env.example` to `.env`.
6. Add your keys to `.env`:

   ```env
   HINDSIGHT_API_KEY=your_hindsight_key
   HINDSIGHT_BASE_URL=https://api.hindsight.ai
   HINDSIGHT_BANK_PREFIX=recalldesk
   GROQ_API_KEY=your_groq_key
   GROQ_MODEL=llama-3.3-70b-versatile
   ```

7. Run:

   ```powershell
   python app.py
   ```

8. Open `http://127.0.0.1:5000` in your browser.

## Hindsight Cloud setup

1. Sign in to Hindsight Cloud.
2. Open the Connect page and create an API key.
3. Set `HINDSIGHT_API_KEY` in `.env`.
4. Keep `HINDSIGHT_BASE_URL=https://api.hindsight.ai`.
5. The app creates a separate bank per customer on first use. If your Cloud workspace requires a different API URL, copy the URL shown in its Connect instructions.

The code uses the official Python client operations:
- `Hindsight(base_url=..., api_key=...)`
- `create_bank(...)`
- `recall(bank_id=..., query=...)`
- `retain(bank_id=..., content=..., context=...)`

## Demo mode

If Hindsight credentials are not configured, the app uses a small local JSON file (`demo_memory.json`) so the interface can still be tested. The UI labels this as **Local demo memory**. Do not describe local demo mode as Hindsight integration during judging.

If Groq is not configured, the app uses a simple fallback reply. For the full AI demo, configure both keys.

## Suggested 60-second judge demo

1. Select **Alex Morgan**.
2. Send: `My laptop Wi-Fi disconnects every 10 minutes. I use Windows 11.`
3. Send another message: `I tried restarting the router, but it did not fix it.`
4. Start a new conversation for Alex (or refresh the page).
5. Send: `The Wi-Fi issue is happening again.`
6. Show the recalled context panel and explain that the conversation was retained in Alex's Hindsight bank.
7. Switch to **Priya Sharma** and show that customer memories are separated.

For a clean before/after demonstration, use the same customer bank and compare a first interaction with a later interaction after memory has been retained.

## Important limitations / next improvements

This is a functional hackathon starter, not a production customer-support system. Before production use, add authentication, consent and retention controls, stronger tenant isolation, rate limiting, robust error handling, tests, and a review step before any customer-impacting action. Avoid entering real personal or sensitive customer data in the demo.

## GitHub submission

Create a new **private** repository first if the team wants to review the code before publishing. Never commit `.env`, API keys, or `demo_memory.json`. Add screenshots, a short architecture diagram, and a README demo video link before final submission.

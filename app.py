import os
import re
import json
from pathlib import Path
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify, g
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)

DATA_FILE = Path("demo_memory.json")
HINDSIGHT_API_KEY = os.getenv("HINDSIGHT_API_KEY", "").strip()
HINDSIGHT_BASE_URL = os.getenv("HINDSIGHT_BASE_URL", "https://api.hindsight.ai").strip()
HINDSIGHT_BANK_PREFIX = os.getenv("HINDSIGHT_BANK_PREFIX", "recalldesk").strip()
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile").strip()

hindsight_client = None
groq_client = None

def get_hindsight():
    if not HINDSIGHT_API_KEY:
        return None

    if not hasattr(g, "hindsight_client"):
        from hindsight_client import Hindsight

        g.hindsight_client = Hindsight(
            base_url=HINDSIGHT_BASE_URL,
            api_key=HINDSIGHT_API_KEY,
            timeout=60.0
        )

    return g.hindsight_client

@app.teardown_appcontext
def close_hindsight(error=None):
    client = g.pop("hindsight_client", None)

    if client is not None:
        client.close()

def get_groq():
    global groq_client
    if not GROQ_API_KEY:
        return None
    if groq_client is None:
        from groq import Groq
        groq_client = Groq(api_key=GROQ_API_KEY)
    return groq_client

def slugify(value):
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return (slug[:35] or "customer")

def bank_id_for(customer):
    # A separate bank per customer prevents one customer's memory being mixed with another's.
    return f"{HINDSIGHT_BANK_PREFIX}-{slugify(customer)}"

def load_demo_memory():
    if DATA_FILE.exists():
        try:
            return json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}

def save_demo_memory(data):
    DATA_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def local_memories(customer):
    return load_demo_memory().get(slugify(customer), [])

def save_local_memory(customer, text):
    data = load_demo_memory()
    key = slugify(customer)
    data.setdefault(key, []).append({
        "text": text,
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    save_demo_memory(data)

def ensure_bank(client, customer):
    bank_id = bank_id_for(customer)

    try:
        client.create_bank(
            bank_id=bank_id,
            name=f"RecallDesk - {customer[:50]}",
            mission=(
                "Remember this customer's support history, reported issues, "
                "environment, preferences, attempted troubleshooting and outcomes. "
                "Use memories only to help support this same customer."
            ),
            disposition={
                "skepticism": 3,
                "literalism": 3,
                "empathy": 4
            }
        )
    except Exception as exc:
        # Don't silently hide genuine bank errors.
        # Existing-bank conflicts can be handled separately if confirmed.
        if "409" not in str(exc) and "already exists" not in str(exc).lower():
            raise

    return bank_id

def get_recalled_context(customer, message):
    client = get_hindsight()
    if client:
        bank_id = ensure_bank(client, customer)
        result = client.recall(
            bank_id=bank_id,
            query=f"Customer: {customer}. Relevant past support issues, preferences, attempted fixes and outcomes for: {message}",
            budget="mid",
            max_tokens=1800
        )
        memories = [{"text": item.text, "type": getattr(item, "type", "memory")} for item in (result.results or [])]
        return memories, "hindsight"
    return local_memories(customer)[-8:], "local-demo"

def generate_reply(customer, message, memories):
    client = get_groq()
    memory_text = "\n".join(f"- {m.get('text', '')}" for m in memories) or "No previous support memories found."
    if client:
        completion = client.chat.completions.create(
            model=GROQ_MODEL,
            temperature=0.35,
            max_tokens=450,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are RecallDesk, a helpful and calm customer support agent. "
                        "Use the supplied customer memories when relevant. Do not claim a past event "
                        "unless it appears in the memories. If there is no relevant history, say so "
                        "naturally and ask focused troubleshooting questions. Never invent completed "
                        "actions, refunds, policies, or technical facts. Keep replies concise."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Customer name: {customer}\nRelevant memories:\n{memory_text}\n\n"
                        f"Current customer message: {message}\n\n"
                        "Write the next support response. If relevant, acknowledge the previous issue "
                        "and what was tried."
                    )
                }
            ]
        )
        return completion.choices[0].message.content.strip()

    # Safe fallback so the app can be previewed before API keys are configured.
    if memories:
        previous = memories[-1].get("text", "")
        return (
            f"Thanks for coming back, {customer}. I found some notes from your earlier support "
            f"conversation: {previous[:240]}. I'll use that context while we look into this. "
            "Could you tell me whether the issue is exactly the same or if anything has changed?"
        )
    return (
        f"Hi {customer}, thanks for contacting support. I'm ready to help with this. "
        "Could you share the product or device you're using and when the issue started?"
    )

@app.get("/")
def home():
    return render_template("index.html")

@app.get("/api/status")
def status():
    return jsonify({
        "hindsight_connected": bool(HINDSIGHT_API_KEY),
        "groq_connected": bool(GROQ_API_KEY),
        "mode": "live" if HINDSIGHT_API_KEY and GROQ_API_KEY else "partial-demo"
    })

@app.post("/api/chat")
def chat():
    body = request.get_json(silent=True) or {}
    customer = (body.get("customer") or "").strip()
    message = (body.get("message") or "").strip()
    if not customer or not message:
        return jsonify({"error": "Enter a customer name and message."}), 400
    if len(customer) > 80 or len(message) > 2000:
        return jsonify({"error": "Please keep the customer name under 80 characters and message under 2,000 characters."}), 400

    try:
        memories, memory_mode = get_recalled_context(customer, message)
        reply = generate_reply(customer, message, memories)

        conversation_record = (
            f"Customer: {customer}\n"
            f"Customer message: {message}\n"
            f"Support agent response: {reply}\n"
            f"Timestamp: {datetime.now(timezone.utc).isoformat()}"
        )

        client = get_hindsight()
        if client:
            bank_id = ensure_bank(client, customer)
            client.retain(
                bank_id=bank_id,
                content=conversation_record,
                context="RecallDesk customer support conversation"
            )
        else:
            save_local_memory(customer, conversation_record)

        return jsonify({
            "customer": customer,
            "reply": reply,
            "memories": memories[-5:],
            "memory_mode": memory_mode,
            "memory_count": len(memories),
            "saved": True
        })
    except Exception as exc:
        app.logger.exception("Chat request failed")
        return jsonify({
            "error": (
                "The request could not be completed. Check your Hindsight/Groq API keys, "
                "bank access, internet connection and terminal error."
            ),
            "detail": str(exc)[:300]
        }), 502

@app.get("/api/customers/<customer>/memories")
def customer_memories(customer):
    try:
        client = get_hindsight()
        if client:
            bank_id = ensure_bank(client, customer)
            result = client.recall(
                bank_id=bank_id,
                query=f"Summarize support history, issues and preferences for customer {customer}",
                budget="mid",
                max_tokens=2200
            )
            items = [{"text": m.text, "type": getattr(m, "type", "memory")} for m in (result.results or [])]
            return jsonify({"memories": items, "mode": "hindsight"})
        return jsonify({"memories": local_memories(customer)[-12:], "mode": "local-demo"})
    except Exception as exc:
        return jsonify({"error": str(exc)[:300]}), 502

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")), debug=True)

from fastapi import FastAPI, Request
from fastapi.responses import Response
from twilio.twiml.messaging_response import MessagingResponse
from openai import OpenAI
import gspread
from oauth2client.service_account import ServiceAccountCredentials
from datetime import datetime
import os
import httpx

# ------------------ OpenAI ------------------
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# ------------------ FastAPI ------------------
app = FastAPI()

# ------------------ Memory ------------------
sessions = {}
leads = {}

# ------------------ Properties ------------------
PROPERTIES = [
    {"type": "apartment", "location": "yas island", "price": 1000000, "beds": 2},
    {"type": "villa",     "location": "saadiyat",   "price": 3000000, "beds": 4},
]

# ------------------ Google Sheets Setup ------------------
def get_sheet():
    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]
    creds = ServiceAccountCredentials.from_json_keyfile_name(
        "service_account.json", scope
    )
    gs_client = gspread.authorize(creds)
    return gs_client.open("RealEstateLeads").sheet1

# ------------------ Calendly ------------------
CALENDLY_LINK = os.environ.get("CALENDLY_LINK", "https://calendly.com/your-agent")

def get_calendly_link(name: str = "") -> str:
    """
    Returns a Calendly scheduling link.
    If you upgrade to Calendly API (paid), you can pre-fill name/email.
    For now this returns the standard booking link which works for demo.
    """
    if name:
        # Pre-fill name in Calendly URL (works on free plan)
        return f"{CALENDLY_LINK}?name={name.replace(' ', '+')}"
    return CALENDLY_LINK

# ------------------ GPT ------------------
def ask_gpt(user: str, message: str) -> str:
    if user not in sessions:
        sessions[user] = [
            {
                "role": "system",
                "content": (
                    "You are a professional real estate assistant for Abu Dhabi. "
                    "Be friendly, concise, and helpful. "
                    "Guide users to share their property requirements: budget, location, type, and bedrooms. "
                    "Properties available: Yas Island apartments and Saadiyat villas. "
                    "Always respond in the same language the user writes in."
                )
            }
        ]

    sessions[user].append({"role": "user", "content": message})
    sessions[user] = sessions[user][-10:]  # keep last 10 messages

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=sessions[user]
    )

    reply = response.choices[0].message.content
    sessions[user].append({"role": "assistant", "content": reply})
    return reply

# ------------------ Core Logic ------------------
def handle_message(user: str, msg: str) -> str:
    if not msg:
        return "Please send a valid message."

    msg_lower = msg.lower().strip()

    # ── Step 0: Greeting ──────────────────────────────────────────────────────
    if msg_lower in ["hi", "hello", "hey", "salam", "السلام عليكم", "مرحبا"]:
        leads[user] = {}
        return (
            "Welcome! 🏡 I'm your Abu Dhabi property assistant.\n\n"
            "Are you looking to *buy* or *rent* a property?"
        )

    # ── Step 1: Intent ────────────────────────────────────────────────────────
    if "buy" in msg_lower or "purchase" in msg_lower:
        leads.setdefault(user, {})["intent"] = "buy"
        return "Great choice! 🏠 What type of property are you looking for?\n\n• Apartment\n• Villa"

    if "rent" in msg_lower or "lease" in msg_lower:
        leads.setdefault(user, {})["intent"] = "rent"
        return "Perfect! 🔑 What type of property are you looking for?\n\n• Apartment\n• Villa"

    # ── Step 2: Property type ─────────────────────────────────────────────────
    if "apartment" in msg_lower or "flat" in msg_lower:
        leads.setdefault(user, {})["type"] = "apartment"
        return "Got it — apartment 🏢\n\nWhich area do you prefer?\n\n• Yas Island\n• Saadiyat"

    if "villa" in msg_lower:
        leads.setdefault(user, {})["type"] = "villa"
        return "Great choice — villa 🌴\n\nWhich area do you prefer?\n\n• Yas Island\n• Saadiyat"

    # ── Step 3: Location ──────────────────────────────────────────────────────
    if "yas" in msg_lower:
        leads.setdefault(user, {})["location"] = "yas island"
        return "Excellent! Yas Island is a fantastic choice 🌊\n\nWhat is your budget in AED?"

    if "saadiyat" in msg_lower:
        leads.setdefault(user, {})["location"] = "saadiyat"
        return "Beautiful area! Saadiyat is one of Abu Dhabi's finest 🎨\n\nWhat is your budget in AED?"

    # ── Step 4: Budget ────────────────────────────────────────────────────────
    if any(char.isdigit() for char in msg_lower) and user in leads and "location" in leads[user] and "budget" not in leads[user]:
        leads[user]["budget"] = msg
        return "Noted! 💰\n\nHow many bedrooms do you need?\n(e.g. 1, 2, 3, 4+)"

    # ── Step 5: Bedrooms → Save lead → Offer meeting ─────────────────────────
    if user in leads and "budget" in leads[user] and "beds" not in leads[user]:
        if any(char.isdigit() for char in msg_lower) or "bed" in msg_lower:
            leads[user]["beds"] = msg
            leads[user]["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M")

            # Save to Google Sheets
            try:
                sheet = get_sheet()
                sheet.append_row([
                    user,
                    leads[user].get("intent", ""),
                    leads[user].get("type", ""),
                    leads[user].get("location", ""),
                    leads[user].get("budget", ""),
                    leads[user].get("beds", ""),
                    leads[user].get("timestamp", ""),
                    "pending"   # status column
                ])
            except Exception as e:
                print(f"Google Sheets error: {e}")

            # Match properties
            matched = [
                p for p in PROPERTIES
                if p["type"] == leads[user].get("type")
                and p["location"] == leads[user].get("location")
            ]

            if matched:
                prop = matched[0]
                prop_msg = (
                    f"✅ Great news! We have a matching property:\n\n"
                    f"🏠 *{prop['type'].title()}* in *{prop['location'].title()}*\n"
                    f"💰 AED {prop['price']:,}\n"
                    f"🛏️ {prop['beds']} Bedrooms\n\n"
                )
            else:
                prop_msg = (
                    "✅ Thank you! Our agent will find the best matching properties for you.\n\n"
                )

            # Calendly booking link
            calendly_link = get_calendly_link()
            booking_msg = (
                f"📅 Would you like to schedule a meeting with our agent?\n"
                f"Book a convenient time here:\n{calendly_link}\n\n"
                f"Or reply *yes* and I'll send you the link again anytime!"
            )

            return prop_msg + booking_msg

    # ── Step 6: User says yes to meeting ─────────────────────────────────────
    if msg_lower in ["yes", "yeah", "sure", "ok", "okay", "book", "meeting", "schedule"]:
        calendly_link = get_calendly_link()
        return (
            f"📅 Perfect! Click the link below to choose a time that works for you:\n\n"
            f"{calendly_link}\n\n"
            f"Our agent will confirm your appointment shortly. "
            f"Is there anything else I can help you with? 😊"
        )

    # ── Fallback: GPT for natural conversation ────────────────────────────────
    return ask_gpt(user, msg)

# ------------------ Webhook ------------------
@app.post("/webhook")
async def whatsapp_webhook(request: Request):
    form  = await request.form()
    data  = dict(form)

    incoming_msg = data.get("Body", "").strip()
    user         = data.get("From", "")

    print(f"[{datetime.now()}] From: {user} | Message: {incoming_msg}")

    if not incoming_msg:
        return Response(content="", media_type="application/xml")

    reply = handle_message(user, incoming_msg)

    resp = MessagingResponse()
    resp.message(reply)
    return Response(content=str(resp), media_type="application/xml")

# ------------------ Health check ------------------
@app.get("/")
async def root():
    return {"status": "✅ Abu Dhabi Real Estate Bot is running!"}

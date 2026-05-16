# 🚀 Deployment Guide — Abu Dhabi Real Estate WhatsApp Bot
## Railway + Twilio Sandbox + Calendly

---

## BEFORE YOU START — What you need ready
- [ ] GitHub account (free) → github.com
- [ ] Railway account (free) → railway.app  
- [ ] Twilio account (free) → twilio.com
- [ ] OpenAI API key → platform.openai.com
- [ ] Calendly account (free) → calendly.com
- [ ] Google account (for Sheets CRM)

---

## STEP 1 — Prepare your files on your Mac

Create a folder called `realestate-bot` on your Desktop.

Put these files inside it:
```
realestate-bot/
├── realState.py          ← your main bot code
├── requirements.txt      ← Python packages
├── Procfile              ← tells Railway how to run it
└── service_account.json  ← Google Sheets credentials (Step 4)
```

---

## STEP 2 — Push to GitHub

1. Go to github.com → click **New Repository**
2. Name it `realestate-bot` → click **Create repository**
3. Open **Terminal** on your Mac and run:

```bash
cd ~/Desktop/realestate-bot
git init
git add .
git commit -m "Initial bot setup"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/realestate-bot.git
git push -u origin main
```

> ⚠️ Replace YOUR_USERNAME with your GitHub username

---

## STEP 3 — Deploy on Railway

1. Go to **railway.app** → Log in with GitHub
2. Click **New Project** → **Deploy from GitHub repo**
3. Select your `realestate-bot` repository
4. Railway will detect your Procfile automatically and start building

### Add Environment Variables (IMPORTANT)
In Railway, click your project → **Variables** tab → Add these:

| Variable Name | Value |
|---|---|
| `OPENAI_API_KEY` | your OpenAI key (starts with sk-...) |
| `CALENDLY_LINK` | your Calendly URL (e.g. calendly.com/yourname/30min) |

> ✅ You do NOT put your API key in the code — Railway keeps it secret

5. After deploy finishes, click **Settings** → copy your **Public URL**
   It will look like: `https://realestate-bot-production.up.railway.app`

---

## STEP 4 — Google Sheets CRM Setup

### Create the spreadsheet
1. Go to Google Sheets → create new sheet
2. Name it exactly: **RealEstateLeads**
3. Add these column headers in Row 1:
   `Phone | Intent | Type | Location | Budget | Bedrooms | Timestamp | Status`

### Create service account credentials
1. Go to console.cloud.google.com
2. Create a new project (or use existing)
3. Enable **Google Sheets API** and **Google Drive API**
4. Go to **IAM & Admin** → **Service Accounts** → Create service account
5. Download the JSON key file
6. Rename it to `service_account.json`
7. Open the JSON file — copy the `client_email` value
8. In your Google Sheet → click **Share** → paste that email → give Editor access

---

## STEP 5 — Twilio Sandbox Setup (Demo — no business account needed)

1. Go to twilio.com → Sign up (free)
2. In the dashboard go to **Messaging** → **Try it out** → **Send a WhatsApp message**
3. You'll see a sandbox number and a join code like: `join shape-moon`
4. On your phone, send that join code to the sandbox WhatsApp number
5. Now configure the webhook:
   - Go to **Sandbox Settings**
   - In "When a message comes in" paste your Railway URL + `/webhook`:
   ```
   https://realestate-bot-production.up.railway.app/webhook
   ```
   - Method: **HTTP POST**
   - Click **Save**

6. Now WhatsApp your sandbox number and the bot will respond! 🎉

---

## STEP 6 — Calendly Setup

1. Go to calendly.com → Sign up free
2. Create an event type: **"Property Viewing Consultation"** → 30 minutes
3. Copy your booking link, e.g.: `https://calendly.com/yourname/property-consultation`
4. Paste it into Railway as the `CALENDLY_LINK` environment variable

---

## STEP 7 — Test your full flow

Send these messages in order to your Twilio sandbox WhatsApp number:

```
You:  hi
Bot:  Welcome! Are you looking to buy or rent?

You:  buy
Bot:  What type of property? Apartment or villa?

You:  villa
Bot:  Which area? Yas Island or Saadiyat?

You:  saadiyat
Bot:  What is your budget in AED?

You:  3000000
Bot:  How many bedrooms?

You:  4
Bot:  ✅ Great news! We have a matching property... + Calendly link

You:  yes
Bot:  Here is your booking link: calendly.com/...
```

Then check your Google Sheet — the lead should appear automatically ✅

---

## Troubleshooting

**Bot not responding?**
→ Check Railway logs (click your project → Logs tab)
→ Make sure webhook URL is correct in Twilio (must end with /webhook)

**Google Sheets not saving?**
→ Make sure you shared the sheet with the service account email
→ Make sure the sheet is named exactly "RealEstateLeads"

**OpenAI errors?**
→ Check your API key in Railway Variables
→ Make sure you have credits at platform.openai.com/usage

**Railway build failed?**
→ Check that requirements.txt and Procfile are in the root folder
→ Check Railway logs for the specific error

---

## What to show clients as your portfolio demo

1. Screen record a WhatsApp conversation going through the full flow
2. Show the Google Sheet filling up with the lead data in real time
3. Show the Calendly booking page that opens from the bot link
4. Show the Railway dashboard with live logs

This demonstrates: Python, FastAPI, OpenAI API, Twilio, Google Sheets API, 
cloud deployment, webhook architecture, and CRM design — all in one project.

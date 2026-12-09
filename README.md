# 🛡️ Lead Scorer with Human-in-the-Loop (HITL)

A production-style FastAPI system that receives lead form submissions via webhook,
scores them with AI, and requires **human approval** before sending any automated action.

## 🌟 Why HITL?

AI is powerful but fallible. Sending emails or updating a CRM based solely on
AI decisions is risky. This system adds a mandatory approval step:
**AI suggests, humans decide, the system acts.**

## ✨ Features

- 📥 **Webhook receiver** with secret token auth
- 🧠 **AI-powered lead scoring** (Claude API, with a mock fallback for testing)
- 🗄️ **SQLite persistence** with idempotency (no duplicate leads)
- ✅ **Human approval workflow** (`/approve/{id}`, `/reject/{id}`)
- 📧 **Email dispatch only after approval**
- 📊 **Audit trail** (`approved_by`, `approved_at`, `email_sent`)
- ⚠️ **Graceful degradation** (Slack optional, Claude optional)

## 🏗️ Architecture

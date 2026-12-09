import json
from fastapi import FastAPI, Header, HTTPException
from pathlib import Path
from models import LeadIn
from services import score_lead_with_ai, send_slack_review_request, send_approval_email
from database import init_db, save_pending_lead, get_lead, update_lead_status, mark_email_sent

CONFIG = json.loads((Path(__file__).parent / "config.json").read_text())
app = FastAPI(title="Lead Scorer with HITL")
conn = init_db()

@app.post("/webhook")
async def receive_lead(lead: LeadIn, x_webhook_token: str = Header(None)):
    if x_webhook_token != CONFIG["webhook_secret"]:
        raise HTTPException(status_code=401, detail="Invalid token")

    # ۱. AI Scoring
    try:
        scored = score_lead_with_ai(lead.message)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI scoring failed: {e}")

    # ۲. ذخیره با status="pending"
    lead_id = save_pending_lead(conn, scored.model_dump(), lead.email)

    # ۳. ارسال پیام تأیید به Slack (نه ایمیل به مشتری!)
    send_slack_review_request(scored, lead.email, lead_id)

    return {
        "status": "pending_approval",
        "lead_id": lead_id,
        "score": scored.model_dump(),
    }

# ─── Endpoint تأیید ───
@app.post("/approve/{lead_id}")
async def approve_lead(lead_id: int, approver: str, x_webhook_token: str = Header(None)):
    if x_webhook_token != CONFIG["webhook_secret"]:
        raise HTTPException(status_code=401, detail="Invalid token")

    lead = get_lead(conn, lead_id)
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    if not update_lead_status(conn, lead_id, "approved", approver):
        raise HTTPException(status_code=409, detail="Lead already processed")

    # بعد از تأیید: ایمیل به مشتری + ثبت نهایی
    from models import LeadScore
    scored = LeadScore(**{k: lead[k] for k in
        ["name", "company", "request_summary", "priority", "category", "reason"]})
    send_approval_email(scored, lead["email"])
    mark_email_sent(conn, lead_id)

    return {"status": "approved", "lead_id": lead_id, "email_sent": True}

# ─── Endpoint رد ───
@app.post("/reject/{lead_id}")
async def reject_lead(lead_id: int, approver: str, x_webhook_token: str = Header(None)):
    if x_webhook_token != CONFIG["webhook_secret"]:
        raise HTTPException(status_code=401, detail="Invalid token")

    if not update_lead_status(conn, lead_id, "rejected", approver):
        raise HTTPException(status_code=409, detail="Lead already processed or not found")

    return {"status": "rejected", "lead_id": lead_id}

@app.get("/")
async def root():
    return {"status": "running", "endpoints": ["/webhook", "/approve/{id}", "/reject/{id}"]}
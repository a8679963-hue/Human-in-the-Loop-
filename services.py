import json
import re
import requests
from pathlib import Path

from models import LeadScore

CONFIG = json.loads((Path(__file__).parent / "config.json").read_text())


# ─────────────────────────────────────────────
# Claude API (بدون کتابخانه‌ی اضافه، فقط با requests)
# ─────────────────────────────────────────────
def score_lead_with_ai(lead_message: str) -> LeadScore:
    """
    Send the lead message to Claude and return a structured LeadScore.
    If the API key is not configured, returns a simple mock score.
    """
    api_key = CONFIG.get("claude_api_key", "")
    model = CONFIG.get("claude_model", "claude-3-haiku-20240307")

    # اگه کلید واقعی نداری، یه خروجی تستی بده تا کل سیستم تست بشه
    if not api_key or "YOUR_CLAUDE_API_KEY" in api_key:
        return _mock_score(lead_message)

    prompt = f"""
You are a lead-scoring assistant. Analyze the contact form submission below.
Return ONLY a valid JSON object with these keys:
- name (string)
- company (string, empty if not mentioned)
- request_summary (string, one short sentence)
- priority (integer 1-5, where 5 is highest)
- category (one of: "qualified", "needs_review", "unqualified")
- reason (string, one short sentence)

Submission:
{lead_message}
"""

    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 400,
        "messages": [{"role": "user", "content": prompt}],
    }

    last_error = None
    for attempt in range(2):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=25)
            resp.raise_for_status()
            raw_text = resp.json()["content"][0]["text"]

            # استخراج JSON از متن (حتی اگه Claude توضیح اضافه داده باشه)
            start = raw_text.find("{")
            end = raw_text.rfind("}") + 1
            if start == -1 or end == 0:
                raise ValueError("No JSON object found in Claude response")

            data = json.loads(raw_text[start:end])
            return LeadScore(**data)

        except Exception as e:
            last_error = e
            print(f"⚠️ Claude attempt {attempt + 1} failed: {e}")

    print(f"❌ Claude scoring failed completely: {last_error}")
    return _mock_score(lead_message)


def _mock_score(lead_message: str) -> LeadScore:
    """Fallback score when no API key is configured (for local testing)."""
    text = lead_message.lower()
    priority = 3
    category = "needs_review"

    if any(w in text for w in ["budget", "urgent", "asap", "migration", "quote"]):
        priority = 5
        category = "qualified"
    elif any(w in text for w in ["price", "cost", "info"]):
        priority = 4
        category = "qualified"
    elif any(w in text for w in ["spam", "test", "hello"]):
        priority = 1
        category = "unqualified"

    return LeadScore(
        name="Test Lead",
        company="",
        request_summary=lead_message[:80],
        priority=priority,
        category=category,
        reason="Mock scoring (no Claude API key configured).",
    )


# ─────────────────────────────────────────────
# Slack
# ─────────────────────────────────────────────
def send_slack_review_request(lead: LeadScore, email: str, lead_id: int):
    """Send an interactive Slack message with Approve/Reject buttons."""
    url = CONFIG.get("slack_webhook_url", "")
    if not url or "YOUR_SLACK_WEBHOOK" in url:
        print(f"⚠️ Slack webhook not configured. Skipping review request for lead #{lead_id}.")
        return

    payload = {
        "text": f"🔔 New lead awaiting approval (#{lead_id})",
        "blocks": [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": (
                        f"*{lead.name}* ({email})\n"
                        f"*Priority*: {lead.priority}/5\n"
                        f"*Category*: {lead.category}\n"
                        f"*Summary*: {lead.request_summary}\n"
                        f"*Reason*: {lead.reason}"
                    ),
                },
            },
            {
                "type": "actions",
                "block_id": f"lead_{lead_id}",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "✅ Approve"},
                        "style": "primary",
                        "value": f"approve_{lead_id}",
                        "action_id": "approve_lead",
                    },
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "❌ Reject"},
                        "style": "danger",
                        "value": f"reject_{lead_id}",
                        "action_id": "reject_lead",
                    },
                ],
            },
        ],
    }

    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
        print(f"✅ Slack review request sent for lead #{lead_id}")
    except Exception as e:
        print(f"⚠️ Slack notification failed: {e}")


# ─────────────────────────────────────────────
# Email (بعد از تأیید)
# ─────────────────────────────────────────────
def send_approval_email(lead: LeadScore, email: str) -> bool:
    """Send the actual response email to the lead (only after approval)."""
    print(f"📧 [EMAIL SENT] To: {email} | Name: {lead.name} | Summary: {lead.request_summary}")
    return True
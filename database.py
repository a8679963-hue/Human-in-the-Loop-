import sqlite3
from pathlib import Path

DB_FILE = Path(__file__).parent / "leads.db"

def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE,
            name TEXT,
            company TEXT,
            request_summary TEXT,
            priority INTEGER,
            category TEXT,
            reason TEXT,
            status TEXT DEFAULT 'pending',
            approved_by TEXT,
            approved_at TEXT,
            email_sent INTEGER DEFAULT 0,
            created_at TEXT
        )
    """)
    conn.commit()
    return conn

def save_pending_lead(conn, lead_data: dict, original_email: str) -> int:
    """Save a scored lead with status='pending' and return its ID."""
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO leads (email, name, company, request_summary, priority, category, reason, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'pending', datetime('now'))
    """, (
        original_email,
        lead_data["name"],
        lead_data.get("company", ""),
        lead_data["request_summary"],
        lead_data["priority"],
        lead_data["category"],
        lead_data["reason"],
    ))
    conn.commit()
    return cursor.lastrowid

def get_lead(conn, lead_id: int) -> dict | None:
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM leads WHERE id = ?", (lead_id,))
    row = cursor.fetchone()
    if not row:
        return None
    cols = [d[0] for d in cursor.description]
    return dict(zip(cols, row))

def update_lead_status(conn, lead_id: int, status: str, approved_by: str | None = None) -> bool:
    """Update lead status (approved / rejected)."""
    cursor = conn.cursor()
    if status == "approved":
        cursor.execute("""
            UPDATE leads SET status = ?, approved_by = ?, approved_at = datetime('now')
            WHERE id = ? AND status = 'pending'
        """, (status, approved_by, lead_id))
    else:
        cursor.execute("""
            UPDATE leads SET status = ? WHERE id = ? AND status = 'pending'
        """, (status, lead_id))
    conn.commit()
    return cursor.rowcount > 0

def mark_email_sent(conn, lead_id: int):
    cursor = conn.cursor()
    cursor.execute("UPDATE leads SET email_sent = 1 WHERE id = ?", (lead_id,))
    conn.commit()
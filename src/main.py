"""
PeopleCRM - SQLite Personal CRM
Manage personal contacts, interactions, and relationships with SQLite storage.
"""
import os
import uuid
import sqlite3
from datetime import datetime, timedelta
from typing import Optional
from contextlib import contextmanager
from pathlib import Path
from pydantic import BaseModel, EmailStr, Field
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
import uvicorn

app = FastAPI(title="PeopleCRM", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DATABASE_PATH = os.getenv("DATABASE_PATH", "peoplecrm.db")


class Contact(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    company: Optional[str] = None
    title: Optional[str] = None
    notes: str = ""
    tags: list[str] = []
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    last_contacted: Optional[str] = None


class Interaction(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    contact_id: str
    interaction_type: str  # call, email, meeting, note
    subject: str
    content: str = ""
    date: str = Field(default_factory=lambda: datetime.utcnow().isoformat())


class Tag(BaseModel):
    name: str
    count: int = 0


def get_db_connection():
    """Get database connection with row factory."""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize database tables."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS contacts (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            company TEXT,
            title TEXT,
            notes TEXT DEFAULT '',
            tags TEXT DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_contacted TEXT
        )
    """)
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS interactions (
            id TEXT PRIMARY KEY,
            contact_id TEXT NOT NULL,
            interaction_type TEXT NOT NULL,
            subject TEXT NOT NULL,
            content TEXT DEFAULT '',
            date TEXT NOT NULL,
            FOREIGN KEY (contact_id) REFERENCES contacts(id) ON DELETE CASCADE
        )
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_contact_id ON interactions(contact_id)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_interaction_date ON interactions(date)
    """)
    
    conn.commit()
    conn.close()


def row_to_contact(row: sqlite3.Row) -> Contact:
    """Convert database row to Contact model."""
    if row is None:
        return None
    import json
    tags = json.loads(row["tags"]) if row["tags"] else []
    return Contact(
        id=row["id"],
        name=row["name"],
        email=row["email"],
        phone=row["phone"],
        company=row["company"],
        title=row["title"],
        notes=row["notes"] or "",
        tags=tags,
        created_at=row["created_at"],
        updated_at=row["updated_at"],
        last_contacted=row["last_contacted"]
    )


def row_to_interaction(row: sqlite3.Row) -> Optional[Interaction]:
    """Convert database row to Interaction model."""
    if row is None:
        return None
    return Interaction(
        id=row["id"],
        contact_id=row["contact_id"],
        interaction_type=row["interaction_type"],
        subject=row["subject"],
        content=row["content"] or "",
        date=row["date"]
    )


# Initialize database
init_db()


@app.get("/")
async def root():
    return {"message": "PeopleCRM API", "version": "1.0.0"}


@app.get("/health")
async def health():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) as count FROM contacts")
    contact_count = cursor.fetchone()["count"]
    cursor.execute("SELECT COUNT(*) as count FROM interactions")
    interaction_count = cursor.fetchone()["count"]
    conn.close()
    return {
        "status": "healthy",
        "contacts": contact_count,
        "interactions": interaction_count
    }


# Contact endpoints
@app.post("/contacts", response_model=Contact)
async def create_contact(contact: Contact):
    import json
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        INSERT INTO contacts (id, name, email, phone, company, title, notes, tags, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        contact.id, contact.name, contact.email, contact.phone,
        contact.company, contact.title, contact.notes,
        json.dumps(contact.tags), contact.created_at, contact.updated_at
    ))
    
    conn.commit()
    conn.close()
    return contact


@app.get("/contacts", response_model=list[Contact])
async def list_contacts(
    search: Optional[str] = None,
    tag: Optional[str] = None,
    company: Optional[str] = None,
    limit: int = Query(default=100, le=500)
):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    query = "SELECT * FROM contacts WHERE 1=1"
    params = []
    
    if search:
        query += " AND (name LIKE ? OR email LIKE ? OR company LIKE ?)"
        search_pattern = f"%{search}%"
        params.extend([search_pattern, search_pattern, search_pattern])
    
    if company:
        query += " AND company = ?"
        params.append(company)
    
    query += " ORDER BY name LIMIT ?"
    params.append(limit)
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    contacts = [row_to_contact(row) for row in rows]
    
    if tag:
        contacts = [c for c in contacts if tag in c.tags]
    
    return contacts


@app.get("/contacts/{contact_id}", response_model=Contact)
async def get_contact(contact_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM contacts WHERE id = ?", (contact_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row is None:
        raise HTTPException(status_code=404, detail="Contact not found")
    
    return row_to_contact(row)


@app.put("/contacts/{contact_id}", response_model=Contact)
async def update_contact(contact_id: str, contact: Contact):
    import json
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM contacts WHERE id = ?", (contact_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Contact not found")
    
    contact.updated_at = datetime.utcnow().isoformat()
    
    cursor.execute("""
        UPDATE contacts SET
            name = ?, email = ?, phone = ?, company = ?, title = ?,
            notes = ?, tags = ?, updated_at = ?, last_contacted = ?
        WHERE id = ?
    """, (
        contact.name, contact.email, contact.phone, contact.company, contact.title,
        contact.notes, json.dumps(contact.tags), contact.updated_at,
        contact.last_contacted, contact_id
    ))
    
    conn.commit()
    conn.close()
    return contact


@app.delete("/contacts/{contact_id}")
async def delete_contact(contact_id: str):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM contacts WHERE id = ?", (contact_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Contact not found")
    
    cursor.execute("DELETE FROM contacts WHERE id = ?", (contact_id,))
    conn.commit()
    conn.close()
    
    return {"message": "Contact deleted"}


# Interaction endpoints
@app.post("/interactions", response_model=Interaction)
async def create_interaction(interaction: Interaction):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM contacts WHERE id = ?", (interaction.contact_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Contact not found")
    
    cursor.execute("""
        INSERT INTO interactions (id, contact_id, interaction_type, subject, content, date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        interaction.id, interaction.contact_id, interaction.interaction_type,
        interaction.subject, interaction.content, interaction.date
    ))
    
    # Update last_contacted on contact
    cursor.execute("""
        UPDATE contacts SET last_contacted = ?, updated_at = ? WHERE id = ?
    """, (interaction.date, datetime.utcnow().isoformat(), interaction.contact_id))
    
    conn.commit()
    conn.close()
    return interaction


@app.get("/contacts/{contact_id}/interactions", response_model=list[Interaction])
async def get_contact_interactions(contact_id: str, limit: int = Query(default=50, le=200)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT id FROM contacts WHERE id = ?", (contact_id,))
    if cursor.fetchone() is None:
        conn.close()
        raise HTTPException(status_code=404, detail="Contact not found")
    
    cursor.execute("""
        SELECT * FROM interactions WHERE contact_id = ?
        ORDER BY date DESC LIMIT ?
    """, (contact_id, limit))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [row_to_interaction(row) for row in rows]


@app.get("/interactions/recent", response_model=list[Interaction])
async def get_recent_interactions(limit: int = Query(default=20, le=100)):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM interactions ORDER BY date DESC LIMIT ?
    """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    return [row_to_interaction(row) for row in rows]


# Tags endpoint
@app.get("/tags", response_model=list[Tag])
async def get_tags():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT tags FROM contacts")
    rows = cursor.fetchall()
    conn.close()
    
    tag_counts = {}
    import json
    for row in rows:
        tags = json.loads(row["tags"]) if row["tags"] else []
        for tag in tags:
            tag_counts[tag] = tag_counts.get(tag, 0) + 1
    
    return [Tag(name=tag, count=count) for tag, count in sorted(tag_counts.items())]


# Statistics endpoint
@app.get("/stats")
async def get_stats():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT COUNT(*) as count FROM contacts")
    total_contacts = cursor.fetchone()["count"]
    
    cursor.execute("SELECT COUNT(*) as count FROM interactions")
    total_interactions = cursor.fetchone()["count"]
    
    cursor.execute("""
        SELECT COUNT(*) as count FROM contacts
        WHERE date(last_contacted) >= date('now', '-7 days')
    """)
    contacted_recently = cursor.fetchone()["count"]
    
    cursor.execute("""
        SELECT COUNT(*) as count FROM contacts
        WHERE last_contacted IS NULL
        OR date(last_contacted) < date('now', '-30 days')
    """)
    needs_followup = cursor.fetchone()["count"]
    
    conn.close()
    
    return {
        "total_contacts": total_contacts,
        "total_interactions": total_interactions,
        "contacted_recently": contacted_recently,
        "needs_followup": needs_followup
    }


if __name__ == "__main__":
    port = int(os.getenv("PORT", 8003))
    uvicorn.run(app, host="0.0.0.0", port=port)

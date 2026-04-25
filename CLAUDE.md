# PeopleCRM - Claude Code Instructions

## Project Overview
PeopleCRM is a SQLite-based personal CRM for managing contacts and tracking interactions.

## Architecture
- FastAPI application with SQLite database
- Contacts and Interactions tables with foreign key relationship
- In-memory tags stored as JSON array in contacts table
- Database initialized on startup

## Key Files
- `src/main.py` - Application with all endpoints
- `requirements.txt` - Dependencies

## Commands
```bash
# Run server on port 8003
python -m uvicorn src.main:app --reload --port 8003

# Database location
DATABASE_PATH=peoplecrm.db python -m uvicorn src.main:app
```

## Database Schema
- **contacts**: id, name, email, phone, company, title, notes, tags (JSON), created_at, updated_at, last_contacted
- **interactions**: id, contact_id (FK), interaction_type, subject, content, date

## Interaction Types
call, email, meeting, note

## Features
- Search by name, email, company
- Filter by tags
- Recent interactions timeline
- Follow-up tracking (contacts not contacted in 30+ days)

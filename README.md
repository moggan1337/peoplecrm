# PeopleCRM

SQLite-based personal CRM for managing contacts, tracking interactions, and maintaining relationships.

## About

PeopleCRM helps you keep track of personal and professional relationships. Store contact details, log interactions (calls, emails, meetings), tag contacts for organization, and get insights on who needs follow-up.

## Features

- **Contact Management**: Full CRUD operations for contacts with detailed profiles
- **Interaction Tracking**: Log calls, emails, meetings, and notes with each contact
- **Tagging System**: Organize contacts with custom tags
- **Search & Filter**: Search by name, email, company; filter by tags
- **Follow-up Reminders**: Identify contacts not contacted recently
- **Statistics Dashboard**: Overview of contacts and interaction metrics
- **SQLite Storage**: Lightweight, file-based database

## Install

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Start the server

```bash
python -m uvicorn src.main:app --reload --port 8003
```

### API Examples

#### Create Contact
```bash
curl -X POST http://localhost:8003/contacts \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "+1234567890",
    "company": "Acme Corp",
    "title": "Engineer",
    "tags": ["work", "tech"]
  }'
```

#### List Contacts
```bash
curl "http://localhost:8003/contacts?search=John"
curl "http://localhost:8003/contacts?company=Acme"
curl "http://localhost:8003/contacts?tag=work"
```

#### Get Contact
```bash
curl http://localhost:8003/contacts/<contact_id>
```

#### Update Contact
```bash
curl -X PUT http://localhost:8003/contacts/<contact_id> \
  -H "Content-Type: application/json" \
  -d '{"name": "John Doe", "email": "john.new@example.com"}'
```

#### Delete Contact
```bash
curl -X DELETE http://localhost:8003/contacts/<contact_id>
```

#### Log Interaction
```bash
curl -X POST http://localhost:8003/interactions \
  -H "Content-Type: application/json" \
  -d '{
    "contact_id": "<contact_id>",
    "interaction_type": "call",
    "subject": "Discussed project timeline",
    "content": "John confirmed the deadline."
  }'
```

#### Get Contact Interactions
```bash
curl "http://localhost:8003/contacts/<contact_id>/interactions"
```

#### Get Recent Interactions
```bash
curl "http://localhost:8003/interactions/recent?limit=10"
```

#### Get Statistics
```bash
curl http://localhost:8003/stats
```

#### List Tags
```bash
curl http://localhost:8003/tags
```

### API Documentation

Visit http://localhost:8003/docs for Swagger UI.

## Project Structure

```
peoplecrm/
├── src/
│   └── main.py          # CRM application with SQLite
├── requirements.txt
├── README.md
└── CLAUDE.md
```

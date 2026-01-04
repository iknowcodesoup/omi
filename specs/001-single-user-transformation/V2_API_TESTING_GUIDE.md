# V2 API Testing Guide

Quick guide for testing the new single-user V2 API endpoints.

---

## Prerequisites

1. Backend dependencies installed:
```bash
cd backend
pip install -r requirements.txt
```

2. Set environment variables for database (optional):
```bash
# Use SQLite (default)
export DATABASE_TYPE=sqlite
export DATABASE_PATH=./omi.db

# OR use PostgreSQL
export DATABASE_TYPE=postgresql
export DATABASE_URL="postgresql://user:pass@localhost:5432/omi"
```

---

## Start the Backend Server

```bash
cd backend
python main.py
```

Or with uvicorn directly:
```bash
cd backend
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The server should start on http://localhost:8000

---

## API Documentation

Once the server is running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

These provide interactive API documentation for all V2 endpoints.

---

## Manual Testing with curl

### Test Conversations API

```bash
# List conversations (should be empty initially)
curl http://localhost:8000/v2/conversations

# Create a conversation
curl -X POST http://localhost:8000/v2/conversations \
  -H "Content-Type: application/json" \
  -d '{
    "id": "test-conv-1",
    "language": "en",
    "transcript_segments": [
      {"text": "Hello", "speaker": 0},
      {"text": "Hi there!", "speaker": 1}
    ]
  }'

# Get specific conversation
curl http://localhost:8000/v2/conversations/test-conv-1

# Update conversation
curl -X PATCH http://localhost:8000/v2/conversations/test-conv-1 \
  -H "Content-Type: application/json" \
  -d '{
    "processing_status": "completed",
    "structured": {
      "title": "Greeting",
      "summary": "A friendly greeting"
    }
  }'

# Search conversations
curl http://localhost:8000/v2/conversations/search/Hello

# Delete conversation
curl -X DELETE http://localhost:8000/v2/conversations/test-conv-1
```

### Test Memories API

```bash
# Create a memory
curl -X POST http://localhost:8000/v2/memories \
  -H "Content-Type: application/json" \
  -d '{
    "id": "mem-1",
    "structured_data": {
      "content": "User likes coffee",
      "type": "preference"
    },
    "category": "preference"
  }'

# List memories
curl http://localhost:8000/v2/memories

# Filter by category
curl "http://localhost:8000/v2/memories?category=preference"

# Get specific memory
curl http://localhost:8000/v2/memories/mem-1

# Update memory
curl -X PATCH http://localhost:8000/v2/memories/mem-1 \
  -H "Content-Type: application/json" \
  -d '{
    "structured_data": {
      "content": "User really loves coffee",
      "type": "preference",
      "strength": "high"
    }
  }'

# Search memories
curl http://localhost:8000/v2/memories/search/coffee

# Delete memory
curl -X DELETE http://localhost:8000/v2/memories/mem-1
```

### Test Chat API

```bash
# Create a chat session
curl -X POST http://localhost:8000/v2/chat/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "id": "chat-1",
    "title": "Help with Python"
  }'

# Add a user message
curl -X POST http://localhost:8000/v2/chat/sessions/chat-1/messages \
  -H "Content-Type: application/json" \
  -d '{
    "role": "user",
    "content": "How do I read a file in Python?"
  }'

# Add an assistant message
curl -X POST http://localhost:8000/v2/chat/sessions/chat-1/messages \
  -H "Content-Type: application/json" \
  -d '{
    "role": "assistant",
    "content": "You can use open() function. Example: with open(\"file.txt\") as f: data = f.read()"
  }'

# Get all messages
curl http://localhost:8000/v2/chat/sessions/chat-1/messages

# Get session with messages
curl "http://localhost:8000/v2/chat/sessions/chat-1?include_messages=true"

# Update session
curl -X PATCH http://localhost:8000/v2/chat/sessions/chat-1 \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Python File I/O Help"
  }'

# List all sessions
curl http://localhost:8000/v2/chat/sessions

# Delete session (also deletes messages)
curl -X DELETE http://localhost:8000/v2/chat/sessions/chat-1
```

### Test Settings API

```bash
# Set a setting
curl -X PUT http://localhost:8000/v2/settings/user_name \
  -H "Content-Type: application/json" \
  -d '{"value": "John Doe"}'

# Set multiple settings
curl -X PUT http://localhost:8000/v2/settings/theme \
  -H "Content-Type: application/json" \
  -d '{"value": "dark"}'

curl -X PUT http://localhost:8000/v2/settings/language \
  -H "Content-Type: application/json" \
  -d '{"value": "en"}'

# Get a setting
curl http://localhost:8000/v2/settings/user_name

# Get with default value
curl "http://localhost:8000/v2/settings/nonexistent?default=default_value"

# List all settings
curl http://localhost:8000/v2/settings

# Delete a setting
curl -X DELETE http://localhost:8000/v2/settings/user_name
```

---

## Testing with Postman

1. Import the OpenAPI spec from http://localhost:8000/openapi.json
2. All V2 endpoints will be available in the collection
3. No authentication required - just make requests directly

---

## Testing with Python

```python
import requests

BASE_URL = "http://localhost:8000"

# Create a conversation
conversation = {
    "id": "test-1",
    "language": "en",
    "transcript_segments": [
        {"text": "Hello world", "speaker": 0}
    ]
}
response = requests.post(f"{BASE_URL}/v2/conversations", json=conversation)
print(response.json())

# List conversations
response = requests.get(f"{BASE_URL}/v2/conversations")
print(response.json())

# Create a memory
memory = {
    "id": "mem-1",
    "structured_data": {"content": "Test memory"},
    "category": "fact"
}
response = requests.post(f"{BASE_URL}/v2/memories", json=memory)
print(response.json())
```

---

## Verify Database

After creating some data, check the SQLite database:

```bash
cd backend
sqlite3 omi.db

# In SQLite shell:
.tables
SELECT * FROM conversations;
SELECT * FROM memories;
SELECT * FROM chat_sessions;
SELECT * FROM messages;
SELECT * FROM settings;
.quit
```

---

## Common Issues

### "Module not found" errors
```bash
# Make sure you're in the backend directory and have installed dependencies
cd backend
pip install -r requirements.txt
```

### "Database not found" or "Table doesn't exist"
The database and tables are created automatically on first run via:
- `init_database()` in `sql_connection.py`
- `Base.metadata.create_all()` in SQLAlchemy

If tables aren't created, check that:
1. `DATABASE_TYPE` environment variable is set correctly
2. Write permissions exist for the database path
3. No errors in server startup logs

### Port already in use
```bash
# Use a different port
uvicorn main:app --port 8001
```

---

## Success Indicators

✅ All endpoints return 200/201/204 status codes for valid requests
✅ Data persists across server restarts
✅ No authentication errors (401)
✅ Clean JSON responses matching Pydantic schemas
✅ Database file (`omi.db`) is created and grows with data

---

## Next Steps

Once manual testing confirms everything works:
1. Run the automated integration tests (once dependency issues are resolved)
2. Update mobile app to use V2 endpoints
3. Test end-to-end with mobile app

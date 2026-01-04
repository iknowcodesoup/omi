"""
Manual test script for V2 API endpoints
"""
import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

def print_test(name, response):
    """Print test result"""
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"Status: {response.status_code}")
    if response.status_code != 204 and response.text:
        print(f"Response: {json.dumps(response.json(), indent=2)}")
    else:
        print("Response: (empty)")
    print(f"{'='*60}")

def test_conversations_api():
    """Test Conversations API"""
    print("\n" + "="*60)
    print("TESTING V2 CONVERSATIONS API")
    print("="*60)

    # 1. List conversations (should be empty)
    r = requests.get(f"{BASE_URL}/v2/conversations")
    print_test("List conversations (empty)", r)
    assert r.status_code == 200
    assert r.json() == []

    # 2. Create a conversation
    conversation = {
        "id": "test-conv-1",
        "language": "en",
        "transcript_segments": [
            {"text": "Hello world", "speaker": 0},
            {"text": "Hi there!", "speaker": 1}
        ]
    }
    r = requests.post(f"{BASE_URL}/v2/conversations", json=conversation)
    print_test("Create conversation", r)
    assert r.status_code == 201

    # 3. Get specific conversation
    r = requests.get(f"{BASE_URL}/v2/conversations/test-conv-1")
    print_test("Get conversation", r)
    assert r.status_code == 200
    assert r.json()["id"] == "test-conv-1"

    # 4. Update conversation
    updates = {
        "processing_status": "completed",
        "structured": {
            "title": "Greeting",
            "summary": "A friendly greeting"
        }
    }
    r = requests.patch(f"{BASE_URL}/v2/conversations/test-conv-1", json=updates)
    print_test("Update conversation", r)
    assert r.status_code == 200

    # 5. Search conversations
    r = requests.get(f"{BASE_URL}/v2/conversations/search/Hello")
    print_test("Search conversations", r)
    assert r.status_code == 200

    # 6. List conversations (should have 1)
    r = requests.get(f"{BASE_URL}/v2/conversations")
    print_test("List conversations (with data)", r)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # 7. Delete conversation
    r = requests.delete(f"{BASE_URL}/v2/conversations/test-conv-1")
    print_test("Delete conversation", r)
    assert r.status_code == 204

    print("\n[OK] All Conversations API tests passed!")

def test_memories_api():
    """Test Memories API"""
    print("\n" + "="*60)
    print("TESTING V2 MEMORIES API")
    print("="*60)

    # 1. Create a memory
    memory = {
        "id": "mem-1",
        "structured_data": {
            "content": "User likes coffee",
            "type": "preference"
        },
        "category": "preference"
    }
    r = requests.post(f"{BASE_URL}/v2/memories", json=memory)
    print_test("Create memory", r)
    assert r.status_code == 201

    # 2. Get specific memory
    r = requests.get(f"{BASE_URL}/v2/memories/mem-1")
    print_test("Get memory", r)
    assert r.status_code == 200
    assert r.json()["id"] == "mem-1"

    # 3. Update memory
    updates = {
        "structured_data": {
            "content": "User really loves coffee",
            "type": "preference",
            "strength": "high"
        }
    }
    r = requests.patch(f"{BASE_URL}/v2/memories/mem-1", json=updates)
    print_test("Update memory", r)
    assert r.status_code == 200

    # 4. List memories
    r = requests.get(f"{BASE_URL}/v2/memories")
    print_test("List memories", r)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # 5. Filter by category
    r = requests.get(f"{BASE_URL}/v2/memories?category=preference")
    print_test("Filter memories by category", r)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # 6. Search memories
    r = requests.get(f"{BASE_URL}/v2/memories/search/coffee")
    print_test("Search memories", r)
    assert r.status_code == 200

    # 7. Delete memory
    r = requests.delete(f"{BASE_URL}/v2/memories/mem-1")
    print_test("Delete memory", r)
    assert r.status_code == 204

    print("\n[OK] All Memories API tests passed!")

def test_chat_api():
    """Test Chat API"""
    print("\n" + "="*60)
    print("TESTING V2 CHAT API")
    print("="*60)

    # 1. Create a chat session
    session = {
        "id": "chat-1",
        "title": "Help with Python"
    }
    r = requests.post(f"{BASE_URL}/v2/chat/sessions", json=session)
    print_test("Create chat session", r)
    assert r.status_code == 201

    # 2. Add user message
    message1 = {
        "role": "user",
        "content": "How do I read a file in Python?"
    }
    r = requests.post(f"{BASE_URL}/v2/chat/sessions/chat-1/messages", json=message1)
    print_test("Add user message", r)
    assert r.status_code == 201

    # 3. Add assistant message
    message2 = {
        "role": "assistant",
        "content": "You can use open() function. Example: with open('file.txt') as f: data = f.read()"
    }
    r = requests.post(f"{BASE_URL}/v2/chat/sessions/chat-1/messages", json=message2)
    print_test("Add assistant message", r)
    assert r.status_code == 201

    # 4. Get all messages
    r = requests.get(f"{BASE_URL}/v2/chat/sessions/chat-1/messages")
    print_test("Get messages", r)
    assert r.status_code == 200
    assert len(r.json()) == 2

    # 5. Get session with messages
    r = requests.get(f"{BASE_URL}/v2/chat/sessions/chat-1?include_messages=true")
    print_test("Get session with messages", r)
    assert r.status_code == 200
    assert "messages" in r.json()

    # 6. Update session
    updates = {
        "title": "Python File I/O Help"
    }
    r = requests.patch(f"{BASE_URL}/v2/chat/sessions/chat-1", json=updates)
    print_test("Update session", r)
    assert r.status_code == 200

    # 7. List all sessions
    r = requests.get(f"{BASE_URL}/v2/chat/sessions")
    print_test("List sessions", r)
    assert r.status_code == 200
    assert len(r.json()) == 1

    # 8. Delete session (cascade deletes messages)
    r = requests.delete(f"{BASE_URL}/v2/chat/sessions/chat-1")
    print_test("Delete session", r)
    assert r.status_code == 204

    print("\n[OK] All Chat API tests passed!")

def test_settings_api():
    """Test Settings API"""
    print("\n" + "="*60)
    print("TESTING V2 SETTINGS API")
    print("="*60)

    # 1. Set a setting
    r = requests.put(f"{BASE_URL}/v2/settings/user_name", json={"value": "John Doe"})
    print_test("Set user_name", r)
    assert r.status_code == 200

    # 2. Set another setting
    r = requests.put(f"{BASE_URL}/v2/settings/theme", json={"value": "dark"})
    print_test("Set theme", r)
    assert r.status_code == 200

    # 3. Get a setting
    r = requests.get(f"{BASE_URL}/v2/settings/user_name")
    print_test("Get user_name", r)
    assert r.status_code == 200
    assert r.json()["value"] == "John Doe"

    # 4. Get with default value
    r = requests.get(f"{BASE_URL}/v2/settings/nonexistent?default=default_value")
    print_test("Get nonexistent setting with default", r)
    assert r.status_code == 200
    assert r.json()["value"] == "default_value"

    # 5. List all settings
    r = requests.get(f"{BASE_URL}/v2/settings")
    print_test("List all settings", r)
    assert r.status_code == 200
    assert "user_name" in r.json()
    assert "theme" in r.json()

    # 6. Delete a setting
    r = requests.delete(f"{BASE_URL}/v2/settings/user_name")
    print_test("Delete setting", r)
    assert r.status_code == 204

    print("\n[OK] All Settings API tests passed!")

if __name__ == "__main__":
    try:
        print("\n" + "="*60)
        print("OMI V2 API MANUAL TESTING")
        print("="*60)

        test_conversations_api()
        test_memories_api()
        test_chat_api()
        test_settings_api()

        print("\n" + "="*60)
        print("[SUCCESS] ALL TESTS PASSED!")
        print("="*60)

    except AssertionError as e:
        print(f"\n[X] TEST FAILED: {e}")
    except requests.exceptions.ConnectionError:
        print("\n[X] ERROR: Cannot connect to server. Is it running on http://localhost:8000?")
    except Exception as e:
        print(f"\n[X] ERROR: {e}")

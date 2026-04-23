"""Test script for the RAG Assistants API."""
import requests
import json
import tempfile
import os

BASE = "http://127.0.0.1:8000"

def test_api():
    # 1. Health check
    print("=== Health Check ===")
    r = requests.get(f"{BASE}/health")
    print(f"  Status: {r.status_code}")
    print(f"  Response: {r.json()}")
    assert r.status_code == 200

    # 2. Create assistant
    print("\n=== Creating Assistant ===")
    r = requests.post(f"{BASE}/assistants", json={
        "name": "Test Bot",
        "description": "Asistente de prueba",
        "system_prompt": "Eres un asistente de prueba."
    })
    print(f"  Status: {r.status_code}")
    assistant = r.json()
    aid = assistant["id"]
    print(f"  ID: {aid}")
    print(f"  Name: {assistant['name']}")
    assert r.status_code == 201

    # 3. List assistants
    print("\n=== Listing Assistants ===")
    r = requests.get(f"{BASE}/assistants")
    print(f"  Status: {r.status_code}")
    data = r.json()
    print(f"  Count: {len(data)}")
    assert r.status_code == 200
    assert len(data) >= 1

    # 4. Get specific assistant
    print("\n=== Get Assistant ===")
    r = requests.get(f"{BASE}/assistants/{aid}")
    print(f"  Status: {r.status_code}")
    print(f"  Name: {r.json()['name']}")
    assert r.status_code == 200

    # 5. Upload a test file
    print("\n=== Upload Test File ===")
    tmp = tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8")
    tmp.write(
        "La capital de Espana es Madrid. "
        "La poblacion de Madrid es de aproximadamente 3.3 millones de habitantes. "
        "Madrid es conocida por el Museo del Prado y el Parque del Retiro."
    )
    tmp.close()
    with open(tmp.name, "rb") as f:
        r = requests.post(
            f"{BASE}/assistants/{aid}/upload",
            files=[("files", ("test_doc.txt", f, "text/plain"))]
        )
    print(f"  Status: {r.status_code}")
    upload_result = r.json()
    print(f"  Message: {upload_result['message']}")
    print(f"  Chunks: {upload_result['total_chunks']}")
    os.unlink(tmp.name)
    assert r.status_code == 200

    # 6. Chat
    print("\n=== Chat ===")
    r = requests.post(f"{BASE}/assistants/{aid}/chat", json={
        "message": "Cual es la capital de Espana?"
    })
    print(f"  Status: {r.status_code}")
    chat = r.json()
    answer = chat["answer"]
    print(f"  Answer: {answer[:300]}")
    print(f"  Sources: {chat['sources']}")
    assert r.status_code == 200
    assert len(answer) > 0

    # 7. Get chat history
    print("\n=== Chat History ===")
    r = requests.get(f"{BASE}/assistants/{aid}/history")
    print(f"  Status: {r.status_code}")
    history = r.json()
    print(f"  Messages: {len(history)}")
    assert r.status_code == 200
    assert len(history) == 2  # user + bot

    # 8. Clear history
    print("\n=== Clear History ===")
    r = requests.delete(f"{BASE}/assistants/{aid}/history")
    print(f"  Status: {r.status_code}")
    assert r.status_code == 204

    # 9. Delete assistant
    print("\n=== Delete Assistant ===")
    r = requests.delete(f"{BASE}/assistants/{aid}")
    print(f"  Status: {r.status_code}")
    assert r.status_code == 204

    # 10. Verify deletion
    print("\n=== Verify Deletion ===")
    r = requests.get(f"{BASE}/assistants/{aid}")
    print(f"  Status: {r.status_code} (expected 404)")
    assert r.status_code == 404

    print("\n" + "=" * 50)
    print("ALL BACKEND TESTS PASSED!")
    print("=" * 50)

if __name__ == "__main__":
    test_api()

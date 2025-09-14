#!/usr/bin/env python3
"""
Test script for ProHunt AI Brain API
"""

import asyncio
import httpx
import json
from datetime import datetime

API_BASE = "http://localhost:8000"

async def test_health():
    """Test health endpoint"""
    print("🔍 Testing health endpoint...")
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(f"{API_BASE}/health")
            if response.status_code == 200:
                print("✅ Health check passed")
                print(f"   Response: {response.json()}")
                return True
        except Exception as e:
            print(f"❌ Health check failed: {e}")
            return False

async def test_chat():
    """Test chat endpoint"""
    print("\n💬 Testing chat endpoint...")

    test_messages = [
        "What is ProHunt.ai?",
        "Tell me about your AI features",
        "How does the job matching work?"
    ]

    async with httpx.AsyncClient(timeout=30.0) as client:
        for message in test_messages:
            print(f"\n   Q: {message}")
            try:
                response = await client.post(
                    f"{API_BASE}/chat",
                    json={
                        "message": message,
                        "include_web_search": False,
                        "use_fast_model": True
                    }
                )

                if response.status_code == 200:
                    data = response.json()
                    print(f"   A: {data['response'][:200]}...")
                    print(f"   Sources: {data['sources_used']}")
                else:
                    print(f"   ❌ Failed: {response.status_code}")

            except Exception as e:
                print(f"   ❌ Error: {e}")

async def test_document_ingestion():
    """Test document ingestion"""
    print("\n📄 Testing document ingestion...")

    sample_docs = [
        {
            "content": "ProHunt.ai is an AI-powered job board that connects talented professionals with their dream jobs using advanced matching algorithms.",
            "title": "ProHunt Overview",
            "source_type": "internal"
        },
        {
            "content": "Our AI analyzes job seekers' skills, experience, and preferences to provide personalized job recommendations with 95% accuracy.",
            "title": "AI Matching System",
            "source_type": "internal"
        },
        {
            "content": "ProHunt has raised $5M in Series A funding led by Tech Ventures, with participation from AI Capital and Future Work Fund.",
            "title": "Funding Information",
            "source_type": "investor_doc"
        }
    ]

    async with httpx.AsyncClient() as client:
        for doc in sample_docs:
            try:
                response = await client.post(
                    f"{API_BASE}/ingest",
                    json=doc
                )

                if response.status_code == 200:
                    print(f"   ✅ Ingested: {doc['title']}")
                else:
                    print(f"   ❌ Failed to ingest: {doc['title']}")

            except Exception as e:
                print(f"   ❌ Error ingesting {doc['title']}: {e}")

async def test_websocket():
    """Test WebSocket connection"""
    print("\n🔌 Testing WebSocket connection...")

    import websockets

    try:
        uri = "ws://localhost:8000/ws"
        async with websockets.connect(uri) as websocket:
            # Receive welcome message
            welcome = await websocket.recv()
            print(f"   ✅ Connected: {json.loads(welcome)['message']}")

            # Send a test message
            await websocket.send(json.dumps({
                "message": "Hello, ProHunt AI!",
                "include_web": False
            }))

            # Receive typing indicator
            typing = await websocket.recv()
            typing_data = json.loads(typing)
            if typing_data["type"] == "typing":
                print("   ✅ Received typing indicator")

            # Receive response
            response = await websocket.recv()
            response_data = json.loads(response)
            print(f"   ✅ Got response: {response_data['message'][:100]}...")

    except Exception as e:
        print(f"   ❌ WebSocket test failed: {e}")

async def main():
    """Run all tests"""
    print("""
    ╔════════════════════════════════════════╗
    ║    ProHunt AI Brain API Test Suite    ║
    ╚════════════════════════════════════════╝
    """)

    # Check if server is running
    server_running = await test_health()

    if not server_running:
        print("\n⚠️  Server is not running. Please start it first:")
        print("   Run: python backend/run.py")
        return

    # Run tests
    await test_document_ingestion()
    await test_chat()
    await test_websocket()

    print("\n✅ All tests completed!")

if __name__ == "__main__":
    asyncio.run(main())
#!/usr/bin/env python3
"""
ProHunt AI Brain - Startup Script
Handles model initialization and server startup
"""

import os
import sys
import asyncio
import uvicorn
from pathlib import Path

# Add backend to path
sys.path.append(str(Path(__file__).parent))

async def check_ollama():
    """Check if Ollama is running"""
    import subprocess
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Ollama is running")
            return True
        else:
            print("❌ Ollama is not running. Please start Ollama first:")
            print("   Run: ollama serve")
            return False
    except FileNotFoundError:
        print("❌ Ollama not found. Please install Ollama first:")
        print("   Visit: https://ollama.ai")
        return False

async def check_qdrant():
    """Check if Qdrant is running"""
    import httpx
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:6333/collections")
            if response.status_code == 200:
                print("✅ Qdrant is running")
                return True
    except:
        print("⚠️  Qdrant is not running. Starting with in-memory mode...")
        print("   For production, run: docker run -p 6333:6333 qdrant/qdrant")
        return False

async def pull_required_models():
    """Pull required Ollama models"""
    import ollama

    models = [
        ("mixtral:8x7b", "Main conversational model"),
        ("phi3:mini", "Fast fallback model"),
        ("nomic-embed-text", "Embedding model")
    ]

    client = ollama.Client()

    for model_name, description in models:
        print(f"📦 Checking {model_name} ({description})...")
        try:
            # Check if model exists
            models_list = client.list()
            model_exists = any(model_name in m.get("name", "")
                              for m in models_list.get("models", []))

            if not model_exists:
                print(f"   Pulling {model_name}... This may take a few minutes...")
                client.pull(model_name)
                print(f"   ✅ {model_name} ready")
            else:
                print(f"   ✅ {model_name} already available")
        except Exception as e:
            print(f"   ⚠️  Could not pull {model_name}: {e}")

def main():
    """Main startup function"""
    print("""
    ╔═══════════════════════════════════════╗
    ║      ProHunt AI Brain v1.0.0         ║
    ║   Self-Learning Knowledge System      ║
    ╚═══════════════════════════════════════╝
    """)

    print("🔍 Checking dependencies...\n")

    # Run async checks
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)

    # Check Ollama
    if not loop.run_until_complete(check_ollama()):
        print("\n⛔ Cannot start without Ollama. Please install and start Ollama first.")
        sys.exit(1)

    # Check Qdrant (optional, will use in-memory if not available)
    loop.run_until_complete(check_qdrant())

    print("\n📦 Setting up AI models...")
    loop.run_until_complete(pull_required_models())

    print("\n🚀 Starting ProHunt AI Brain server...\n")
    print("=" * 50)
    print("📌 API Documentation: http://localhost:8000/docs")
    print("🔌 WebSocket Chat: ws://localhost:8000/ws")
    print("💬 REST Chat: POST http://localhost:8000/chat")
    print("=" * 50)
    print("\nPress CTRL+C to stop the server\n")

    # Start FastAPI server
    uvicorn.run(
        "api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 ProHunt AI Brain shutting down...")
        sys.exit(0)
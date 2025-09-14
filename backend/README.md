# ProHunt AI Brain - Backend

## Overview
Self-learning AI knowledge system for ProHunt.ai with dual purpose:
- Internal team knowledge management
- Investor-facing intelligent chatbot

## Architecture
- **LLM**: Ollama with local models (Mixtral, Phi-3)
- **Vector DB**: Qdrant for knowledge storage
- **Web Framework**: FastAPI with WebSocket support
- **Search**: DuckDuckGo for privacy-focused web research

## Prerequisites

### 1. Install Ollama
```bash
# Windows
# Download from: https://ollama.ai/download

# Mac
brew install ollama

# Linux
curl -fsSL https://ollama.ai/install.sh | sh
```

### 2. Start Ollama
```bash
ollama serve
```

### 3. Install Qdrant (Optional - will use in-memory if not available)
```bash
# Using Docker (recommended)
docker run -p 6333:6333 qdrant/qdrant

# Or use in-memory mode (auto-enabled if Docker not available)
```

## Installation

### 1. Install Python dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 2. Start the server
```bash
# Option 1: Using the startup script (recommended)
python run.py

# Option 2: Direct with uvicorn
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000
```

The startup script will:
- Check if Ollama is running
- Pull required models automatically
- Start the FastAPI server

## API Endpoints

### REST API
- **Health Check**: `GET http://localhost:8000/health`
- **Chat**: `POST http://localhost:8000/chat`
- **Feedback**: `POST http://localhost:8000/feedback`
- **Document Ingestion**: `POST http://localhost:8000/ingest`
- **Analytics**: `GET http://localhost:8000/analytics`

### WebSocket
- **Real-time Chat**: `ws://localhost:8000/ws`

### Documentation
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

## Testing

Run the test suite:
```bash
python test_api.py
```

## Usage Examples

### 1. Chat Request
```python
import httpx

response = httpx.post("http://localhost:8000/chat", json={
    "message": "What is ProHunt.ai?",
    "include_web_search": True,
    "use_fast_model": False
})

print(response.json())
```

### 2. Document Ingestion
```python
response = httpx.post("http://localhost:8000/ingest", json={
    "content": "ProHunt raised $5M in Series A funding...",
    "title": "Funding Announcement",
    "source_type": "investor_doc",
    "metadata": {"date": "2024-01-13"}
})
```

### 3. WebSocket Chat
```python
import websockets
import json

async with websockets.connect("ws://localhost:8000/ws") as ws:
    # Send message
    await ws.send(json.dumps({
        "message": "Tell me about ProHunt",
        "include_web": True
    }))

    # Receive response
    response = await ws.recv()
    print(json.loads(response))
```

## Models Used

| Model | Purpose | Size | Speed |
|-------|---------|------|-------|
| mixtral:8x7b | Main conversational AI | 26GB | Slow but accurate |
| phi3:mini | Fast responses | 2.3GB | Very fast |
| nomic-embed-text | Text embeddings | 274MB | Fast |

## Source Attribution

The system uses visual tags to indicate information sources:
- 📊 **ProHunt Data** - Internal knowledge (highest priority)
- 🧠 **AI Learned** - Knowledge from conversations
- 📄 **Investor Doc** - Investor documents
- 👥 **Team Input** - Team contributions
- 🌐 **Web Research** - External web sources

## Performance Targets
- Response time: <2 seconds (cached), <5 seconds (with web search)
- Concurrent users: 10+ simultaneous conversations
- Knowledge base: Scales to millions of documents

## Troubleshooting

### Ollama not found
```bash
# Install Ollama from https://ollama.ai
```

### Models not downloading
```bash
# Manually pull models
ollama pull mixtral:8x7b
ollama pull phi3:mini
ollama pull nomic-embed-text
```

### Port already in use
```bash
# Change port in run.py or use:
uvicorn api.main:app --port 8001
```

## Next Steps
1. Deploy with Docker
2. Add authentication
3. Implement caching with Redis
4. Add monitoring with Prometheus
5. Build React frontend
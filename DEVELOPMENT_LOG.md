# ProHunt AI Brain - Development Log

## Project Overview
Building a self-learning AI knowledge system for ProHunt.ai with dual purpose:
1. Internal team knowledge management
2. Investor-facing intelligent chatbot

## Architecture Decisions

### Why This Stack?

#### **Core LLM: Ollama + Local Models**
- **Choice:** Mixtral 8x7b (main), Phi-3 (backup), BGE-M3 (embeddings)
- **Why:**
  - No API costs or rate limits
  - Full data privacy - crucial for investor conversations
  - Can fine-tune on ProHunt specific data
  - Mixtral chosen for best quality/performance ratio

#### **Vector Database: Qdrant**
- **Why:**
  - Better performance than Chroma for production
  - Built-in filtering capabilities for source separation
  - Supports metadata filtering (internal vs web sources)
  - Scales to millions of documents

#### **Backend: FastAPI (Python)**
- **Why:**
  - Native async support for concurrent operations
  - Better AI/ML ecosystem than Node.js
  - Easy integration with LangChain
  - WebSocket support for real-time chat

#### **Knowledge Management: Hybrid Approach**
- **Structure:**
  - Internal knowledge (highest priority)
  - Web search results (cached, lower priority)
  - Learned from conversations (self-improving)
- **Why:** Clear source attribution builds trust with investors

### Key Features Implementation

#### **1. Source Attribution System**
```python
# response_formatter.py
- Visual tags: 📊 ProHunt Data, 🌐 Web Research, 🧠 AI Learned
- Confidence scoring based on source type
- Internal sources get 1.0 confidence, web gets 0.8
```
**Why:** Investors need to know if info comes from ProHunt or web

#### **2. Self-Learning Pipeline**
```python
# knowledge_engine.py - learn_from_conversation()
- Stores Q&A pairs with feedback
- Adjusts confidence based on thumbs up/down
- Builds knowledge graph over time
```
**Why:** System improves without manual updates

#### **3. Web Search Integration**
```python
# web_search.py
- DuckDuckGo for privacy
- 24-hour cache to reduce redundant searches
- Content extraction with trafilatura
```
**Why:** Provides market context while preserving ProHunt's perspective

#### **4. Response Formatting**
```python
# format_response() method
- Groups sources by type
- Shows conflicting information clearly
- Maintains ProHunt perspective as primary
```
**Why:** Transparency builds investor confidence

## File Structure
```
prohunt-brain/
├── backend/
│   ├── core/
│   │   ├── knowledge_engine.py    # RAG + vector storage
│   │   ├── response_formatter.py  # Source attribution
│   │   ├── web_search.py         # Internet research
│   │   └── llm_manager.py        # Ollama integration (next)
│   ├── api/
│   │   └── main.py               # FastAPI endpoints (next)
│   └── requirements.txt
├── frontend/
│   └── [React UI - to build]
├── knowledge-base/
│   ├── company/
│   ├── product/
│   └── investors/
└── DEVELOPMENT_LOG.md (this file)
```

## Next Steps
1. ✅ Core knowledge engine with source types
2. ✅ Web search with caching
3. ✅ Response formatter with attribution
4. ⏳ LLM manager for Ollama
5. ⏳ FastAPI endpoints
6. ⏳ Self-learning feedback loop
7. ⏳ Frontend chat interface
8. ⏳ Investor UI with premium design

## Technical Decisions Log

### 2024-01-XX - Initial Architecture
- **Decision:** No user profiles in Phase 1
- **Reason:** Simpler to validate core functionality first
- **Impact:** Faster MVP, can add profiles later

### 2024-01-XX - Source Attribution
- **Decision:** Visual tags + confidence scores
- **Reason:** Investors need transparency on data sources
- **Impact:** Builds trust, allows verification

### 2024-01-XX - Self-Learning
- **Decision:** Store all Q&A with feedback scores
- **Reason:** System improves without manual intervention
- **Impact:** Better responses over time, reduced maintenance

## Performance Targets
- Response time: <2 seconds for cached, <5 seconds with web search
- Accuracy: 95% for internal data, 80% for web research
- Uptime: 99.9% for investor-facing version
- Concurrent users: Support 10+ simultaneous conversations
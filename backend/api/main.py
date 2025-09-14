from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Optional
import asyncio
import json
from datetime import datetime
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.knowledge_engine import ProHuntKnowledgeEngine, SourceType
from core.llm_manager import LLMManager
from core.response_formatter import ResponseFormatter
from core.web_search import WebSearchEngine

# Initialize FastAPI app
app = FastAPI(
    title="ProHunt AI Brain",
    description="Self-learning AI knowledge system for ProHunt.ai",
    version="1.0.0"
)

# Configure CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure specific origins in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize core components
knowledge_engine = ProHuntKnowledgeEngine()
llm_manager = LLMManager()
response_formatter = ResponseFormatter()
web_search = WebSearchEngine()

# Connection manager for WebSocket
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.conversation_history: Dict[str, List] = {}

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        # Send welcome message
        await websocket.send_json({
            "type": "system",
            "message": "Connected to ProHunt AI Brain",
            "timestamp": datetime.now().isoformat()
        })

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_message(self, websocket: WebSocket, message: dict):
        await websocket.send_json(message)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            await connection.send_json(message)

manager = ConnectionManager()

# Request/Response Models
class ChatRequest(BaseModel):
    message: str
    include_web_search: bool = True
    conversation_id: Optional[str] = None
    use_fast_model: bool = False

class ChatResponse(BaseModel):
    response: str
    formatted_response: Dict
    sources_used: Dict
    conversation_id: str
    timestamp: str

class FeedbackRequest(BaseModel):
    conversation_id: str
    message_id: str
    feedback: str  # "positive", "negative", or specific text
    question: str
    answer: str

class DocumentIngestionRequest(BaseModel):
    content: str
    title: str
    source_type: str  # "internal", "investor_doc", "team_input"
    metadata: Dict = {}

class AnalyticsResponse(BaseModel):
    total_conversations: int
    total_messages: int
    knowledge_sources: Dict
    popular_topics: List[str]
    feedback_stats: Dict

# API Endpoints

@app.get("/")
async def root():
    return {
        "service": "ProHunt AI Brain",
        "status": "operational",
        "endpoints": {
            "chat": "/chat",
            "feedback": "/feedback",
            "ingest": "/ingest",
            "analytics": "/analytics",
            "websocket": "/ws"
        }
    }

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint for AI conversations
    """
    try:
        # Generate conversation ID if not provided
        conversation_id = request.conversation_id or f"conv_{datetime.now().timestamp()}"

        # Search knowledge base
        knowledge_results = await knowledge_engine.query_with_sources(
            query=request.message,
            include_web=request.include_web_search
        )

        # Perform web search if enabled and needed
        web_results = []
        if request.include_web_search and len(knowledge_results) < 3:
            web_results = await web_search.search(request.message, max_results=3)

            # Add web results to knowledge
            for result in web_results:
                knowledge_results.append({
                    "content": result["content"],
                    "source": "web",
                    "confidence": 0.7,
                    "metadata": {"url": result["url"], "domain": result["domain"]},
                    "tag": "🌐 Web Research"
                })

        # Generate response using LLM
        response_text, metadata = await llm_manager.generate_response(
            prompt=request.message,
            context=knowledge_results,
            use_fast=request.use_fast_model
        )

        # Format response with sources
        formatted = response_formatter.format_response(
            main_response=response_text,
            sources=knowledge_results
        )

        # Store conversation for learning
        await knowledge_engine.learn_from_conversation(
            question=request.message,
            answer=response_text,
            feedback=None  # Will be updated via feedback endpoint
        )

        return ChatResponse(
            response=response_text,
            formatted_response=formatted,
            sources_used=formatted["sources_used"],
            conversation_id=conversation_id,
            timestamp=datetime.now().isoformat()
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/feedback")
async def submit_feedback(request: FeedbackRequest):
    """
    Submit feedback for a conversation to improve the AI
    """
    try:
        # Analyze feedback
        analysis = await llm_manager.analyze_feedback(
            question=request.question,
            answer=request.answer,
            feedback=request.feedback
        )

        # Update knowledge with feedback
        await knowledge_engine.learn_from_conversation(
            question=request.question,
            answer=request.answer,
            feedback=request.feedback
        )

        return {
            "status": "success",
            "message": "Feedback recorded and analyzed",
            "analysis": analysis,
            "conversation_id": request.conversation_id
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/ingest")
async def ingest_document(request: DocumentIngestionRequest):
    """
    Ingest new documents into the knowledge base
    """
    try:
        # Determine source type
        source_type_map = {
            "internal": SourceType.INTERNAL,
            "investor_doc": SourceType.INVESTOR_DOC,
            "team_input": SourceType.TEAM_INPUT
        }

        source_type = source_type_map.get(request.source_type, SourceType.INTERNAL)

        # Add to knowledge base
        await knowledge_engine.add_knowledge(
            content=request.content,
            source_type=source_type,
            metadata={
                **request.metadata,
                "title": request.title,
                "ingested_at": datetime.now().isoformat()
            }
        )

        return {
            "status": "success",
            "message": f"Document '{request.title}' ingested successfully",
            "source_type": source_type.value
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics():
    """
    Get analytics about the AI system usage
    """
    try:
        # This would connect to actual analytics in production
        # For now, return mock data structure
        return AnalyticsResponse(
            total_conversations=0,
            total_messages=0,
            knowledge_sources={
                "internal": 0,
                "web": 0,
                "learned": 0,
                "investor_doc": 0,
                "team_input": 0
            },
            popular_topics=[],
            feedback_stats={
                "positive": 0,
                "negative": 0,
                "total": 0
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time chat
    """
    await manager.connect(websocket)
    session_id = f"ws_{datetime.now().timestamp()}"

    try:
        while True:
            # Receive message
            data = await websocket.receive_json()

            # Process message
            message = data.get("message", "")
            include_web = data.get("include_web", True)

            # Send typing indicator
            await manager.send_message(websocket, {
                "type": "typing",
                "timestamp": datetime.now().isoformat()
            })

            # Get knowledge and generate response
            knowledge_results = await knowledge_engine.query_with_sources(
                query=message,
                include_web=include_web
            )

            response_text, metadata = await llm_manager.generate_response(
                prompt=message,
                context=knowledge_results,
                use_fast=False
            )

            formatted = response_formatter.format_response(
                main_response=response_text,
                sources=knowledge_results
            )

            # Send response
            await manager.send_message(websocket, {
                "type": "response",
                "message": response_text,
                "formatted": formatted["formatted_text"],
                "sources": formatted["sources_used"],
                "timestamp": datetime.now().isoformat(),
                "session_id": session_id
            })

            # Store for learning
            await knowledge_engine.learn_from_conversation(
                question=message,
                answer=response_text,
                feedback=None
            )

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        print(f"WebSocket client {session_id} disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)

@app.on_event("startup")
async def startup_event():
    """
    Initialize models on startup
    """
    print("🚀 ProHunt AI Brain starting up...")
    print("📦 Checking and pulling required models...")

    # Pull models if needed
    await llm_manager.pull_models()

    print("✅ All systems operational!")

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {
            "knowledge_engine": "operational",
            "llm_manager": "operational",
            "web_search": "operational"
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
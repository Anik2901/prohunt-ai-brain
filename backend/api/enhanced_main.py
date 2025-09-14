"""
Enhanced Production API for ProHunt AI Brain
With authentication, rate limiting, and integrations
"""

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect, Depends, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel
from typing import List, Dict, Optional, Any
import asyncio
import json
from datetime import datetime
import sys
import os
import structlog

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.enhanced_knowledge_engine import EnhancedKnowledgeEngine
from core.llm_manager import LLMManager
from core.response_formatter import ResponseFormatter
from core.web_search import WebSearchEngine
from core.integrations.notion_integration import NotionIntegration
from core.integrations.gmail_integration import GmailIntegration
from core.auth import AuthManager, RateLimiter, PermissionChecker, get_current_user, check_rate_limit
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

# Configure structured logging
logger = structlog.get_logger()

# Initialize FastAPI app
app = FastAPI(
    title="ProHunt AI Brain - Production",
    description="Enterprise-grade self-learning AI knowledge system",
    version="2.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://prohunt.ai", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configuration
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/prohunt")
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
NOTION_API_KEY = os.getenv("NOTION_API_KEY")
GMAIL_CREDENTIALS = os.getenv("GMAIL_CREDENTIALS_FILE")

# Initialize components
knowledge_engine = None
llm_manager = None
response_formatter = None
web_search = None
notion_integration = None
gmail_integration = None
auth_manager = None
rate_limiter = None
permission_checker = None
redis_client = None
db_engine = None
db_session = None

# Request/Response Models
class EnhancedChatRequest(BaseModel):
    message: str
    include_web_search: bool = True
    include_graph_context: bool = True
    conversation_id: Optional[str] = None
    use_fast_model: bool = False
    filters: Optional[Dict] = None
    stream: bool = False

class IntegrationSyncRequest(BaseModel):
    integration: str  # "notion" or "gmail"
    config: Dict
    full_sync: bool = False

class KnowledgeGraphRequest(BaseModel):
    format: str = "json"  # "json" or "gexf"
    depth: int = 2
    node_limit: int = 100

class BulkIngestionRequest(BaseModel):
    documents: List[Dict]
    source_type: str
    verified: bool = False
    tags: Optional[List[str]] = None

# Startup and Shutdown Events
@app.on_event("startup")
async def startup_event():
    """
    Initialize all components on startup
    """
    global knowledge_engine, llm_manager, response_formatter, web_search
    global notion_integration, gmail_integration, auth_manager, rate_limiter
    global permission_checker, redis_client, db_engine, db_session

    logger.info("starting_prohunt_brain", version="2.0.0")

    try:
        # Initialize database
        db_engine = create_async_engine(DATABASE_URL, echo=False)
        db_session = async_sessionmaker(db_engine)

        # Initialize Redis
        redis_client = await redis.from_url(REDIS_URL)

        # Initialize core components
        knowledge_engine = EnhancedKnowledgeEngine(
            database_url=DATABASE_URL,
            redis_url=REDIS_URL
        )
        await knowledge_engine.initialize()

        llm_manager = LLMManager()
        await llm_manager.pull_models()

        response_formatter = ResponseFormatter()
        web_search = WebSearchEngine()

        # Initialize auth components
        auth_manager = AuthManager(redis_client, db_session)
        rate_limiter = RateLimiter(redis_client)
        permission_checker = PermissionChecker()

        # Initialize integrations
        if NOTION_API_KEY:
            notion_integration = NotionIntegration(NOTION_API_KEY, knowledge_engine)
            logger.info("notion_integration_enabled")

        if GMAIL_CREDENTIALS:
            gmail_integration = GmailIntegration(GMAIL_CREDENTIALS, knowledge_engine=knowledge_engine)
            await gmail_integration.authenticate()
            logger.info("gmail_integration_enabled")

        logger.info("startup_complete", status="ready")

    except Exception as e:
        logger.error("startup_failed", error=str(e))
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """
    Cleanup on shutdown
    """
    logger.info("shutting_down")

    if knowledge_engine:
        await knowledge_engine.cleanup()

    if redis_client:
        await redis_client.close()

    if db_engine:
        await db_engine.dispose()

    logger.info("shutdown_complete")

# Enhanced API Endpoints

@app.post("/api/v2/chat")
async def enhanced_chat(
    request: EnhancedChatRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user),
    rate_limit_stats=Depends(check_rate_limit)
):
    """
    Enhanced chat with authentication and advanced features
    """
    start_time = datetime.now()

    try:
        # Log request
        logger.info("chat_request",
                   user=current_user.username,
                   message_preview=request.message[:50])

        # Query knowledge with filters
        knowledge_results = await knowledge_engine.query_with_context(
            query=request.message,
            filters=request.filters,
            include_graph=request.include_graph_context
        )

        # Web search if needed
        if request.include_web_search and len(knowledge_results) < 5:
            web_results = await web_search.search(request.message)
            for result in web_results:
                knowledge_results.append({
                    "content": result["content"],
                    "source_type": "web",
                    "confidence": 0.7,
                    "metadata": {"url": result["url"]},
                    "verified": False
                })

        # Generate response
        response_text, metadata = await llm_manager.generate_response(
            prompt=request.message,
            context=knowledge_results,
            use_fast=request.use_fast_model
        )

        # Format response
        formatted = response_formatter.format_response(
            main_response=response_text,
            sources=knowledge_results
        )

        # Calculate response time
        response_time = (datetime.now() - start_time).total_seconds()

        # Store conversation in background
        conversation_id = request.conversation_id or f"conv_{datetime.now().timestamp()}"
        background_tasks.add_task(
            store_conversation,
            conversation_id,
            request.message,
            response_text,
            knowledge_results,
            current_user.user_id,
            response_time
        )

        # Log success
        logger.info("chat_response_success",
                   user=current_user.username,
                   response_time=response_time)

        return {
            "response": response_text,
            "formatted": formatted,
            "conversation_id": conversation_id,
            "metadata": {
                **metadata,
                "response_time": response_time,
                "sources_count": len(knowledge_results),
                "rate_limit": rate_limit_stats
            }
        }

    except Exception as e:
        logger.error("chat_error", user=current_user.username, error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/v2/sync")
async def sync_integration(
    request: IntegrationSyncRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user)
):
    """
    Sync data from integrations (Notion, Gmail)
    """
    # Check permission
    if not permission_checker.has_permission(current_user.permissions, "integration"):
        raise HTTPException(status_code=403, detail="Integration permission required")

    try:
        if request.integration == "notion":
            if not notion_integration:
                raise HTTPException(status_code=400, detail="Notion integration not configured")

            # Start sync in background
            background_tasks.add_task(
                sync_notion,
                request.config.get("database_ids"),
                request.full_sync
            )

            return {"status": "sync_started", "integration": "notion"}

        elif request.integration == "gmail":
            if not gmail_integration:
                raise HTTPException(status_code=400, detail="Gmail integration not configured")

            # Start sync in background
            background_tasks.add_task(
                sync_gmail,
                request.config.get("query"),
                request.config.get("max_results", 100)
            )

            return {"status": "sync_started", "integration": "gmail"}

        else:
            raise HTTPException(status_code=400, detail=f"Unknown integration: {request.integration}")

    except Exception as e:
        logger.error("sync_error", integration=request.integration, error=str(e))
        raise

@app.post("/api/v2/bulk-ingest")
async def bulk_ingest(
    request: BulkIngestionRequest,
    background_tasks: BackgroundTasks,
    current_user=Depends(get_current_user)
):
    """
    Bulk document ingestion with background processing
    """
    # Check permission
    if not permission_checker.has_permission(current_user.permissions, "write"):
        raise HTTPException(status_code=403, detail="Write permission required")

    try:
        # Start ingestion in background
        background_tasks.add_task(
            process_bulk_ingestion,
            request.documents,
            request.source_type,
            request.verified,
            request.tags,
            current_user.user_id
        )

        return {
            "status": "ingestion_started",
            "documents_count": len(request.documents),
            "estimated_time": len(request.documents) * 0.5  # seconds
        }

    except Exception as e:
        logger.error("bulk_ingest_error", user=current_user.username, error=str(e))
        raise

@app.get("/api/v2/knowledge-graph")
async def get_knowledge_graph(
    format: str = "json",
    current_user=Depends(get_current_user)
):
    """
    Export knowledge graph for visualization
    """
    try:
        graph_data = await knowledge_engine.export_knowledge_graph(format)

        if format == "json":
            return JSONResponse(content=graph_data)
        else:
            # Return as downloadable file
            return StreamingResponse(
                io.StringIO(graph_data),
                media_type="application/xml",
                headers={"Content-Disposition": f"attachment; filename=knowledge_graph.{format}"}
            )

    except Exception as e:
        logger.error("graph_export_error", error=str(e))
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/v2/analytics/dashboard")
async def get_analytics_dashboard(
    current_user=Depends(get_current_user)
):
    """
    Get comprehensive analytics dashboard
    """
    # Check permission
    if not permission_checker.has_permission(current_user.permissions, "admin"):
        raise HTTPException(status_code=403, detail="Admin permission required")

    try:
        analytics = await knowledge_engine.get_analytics()

        # Add user-specific stats
        user_stats = await rate_limiter.get_usage_stats(current_user.user_id)

        return {
            "system": analytics,
            "user": user_stats,
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error("analytics_error", error=str(e))
        raise

@app.websocket("/ws/v2/chat")
async def websocket_chat(
    websocket: WebSocket,
    api_key: Optional[str] = None
):
    """
    Enhanced WebSocket for real-time chat with streaming
    """
    await websocket.accept()
    session_id = f"ws_{datetime.now().timestamp()}"

    try:
        # Authenticate via API key if provided
        if api_key:
            api_key_obj = await auth_manager.verify_api_key(api_key)
            if not api_key_obj:
                await websocket.send_json({"error": "Invalid API key"})
                await websocket.close()
                return

        logger.info("websocket_connected", session_id=session_id)

        while True:
            # Receive message
            data = await websocket.receive_json()

            # Process message
            message = data.get("message", "")
            stream = data.get("stream", False)

            if stream:
                # Stream response chunks
                await stream_response(websocket, message, session_id)
            else:
                # Send complete response
                await send_complete_response(websocket, message, session_id)

    except WebSocketDisconnect:
        logger.info("websocket_disconnected", session_id=session_id)
    except Exception as e:
        logger.error("websocket_error", session_id=session_id, error=str(e))
        await websocket.close()

# Background Tasks
async def store_conversation(conversation_id, question, answer, sources, user_id, response_time):
    """
    Store conversation in database
    """
    try:
        from core.enhanced_knowledge_engine import ConversationHistory

        async with db_session() as session:
            conversation = ConversationHistory(
                id=conversation_id,
                question=question,
                answer=answer,
                sources_used={"sources": [s["source_type"] for s in sources]},
                user_id=user_id,
                response_time=response_time,
                session_id=conversation_id.split("_")[0]
            )
            session.add(conversation)
            await session.commit()

        # Also learn from conversation
        await knowledge_engine.learn_from_conversation(question, answer, None)

    except Exception as e:
        logger.error("store_conversation_error", error=str(e))

async def sync_notion(database_ids, full_sync):
    """
    Background task to sync Notion
    """
    try:
        results = await notion_integration.sync_workspace(database_ids, full_sync)
        logger.info("notion_sync_complete", results=results)
    except Exception as e:
        logger.error("notion_sync_error", error=str(e))

async def sync_gmail(query, max_results):
    """
    Background task to sync Gmail
    """
    try:
        results = await gmail_integration.sync_emails(query, max_results)
        logger.info("gmail_sync_complete", results=results)
    except Exception as e:
        logger.error("gmail_sync_error", error=str(e))

async def process_bulk_ingestion(documents, source_type, verified, tags, user_id):
    """
    Process bulk document ingestion
    """
    try:
        success_count = 0
        for doc in documents:
            try:
                await knowledge_engine.add_knowledge(
                    content=doc.get("content"),
                    source_type=source_type,
                    metadata={**doc.get("metadata", {}), "ingested_by": user_id},
                    verified=verified,
                    tags=tags
                )
                success_count += 1
            except Exception as e:
                logger.error("document_ingestion_error", document=doc.get("title"), error=str(e))

        logger.info("bulk_ingestion_complete",
                   user=user_id,
                   total=len(documents),
                   success=success_count)

    except Exception as e:
        logger.error("bulk_ingestion_error", error=str(e))

async def stream_response(websocket, message, session_id):
    """
    Stream response in chunks
    """
    # Implementation for streaming responses
    pass

async def send_complete_response(websocket, message, session_id):
    """
    Send complete response
    """
    # Implementation for complete responses
    pass

# Health and Monitoring
@app.get("/health")
async def health_check():
    """
    Comprehensive health check
    """
    health_status = {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "components": {}
    }

    # Check Redis
    try:
        await redis_client.ping()
        health_status["components"]["redis"] = "healthy"
    except:
        health_status["components"]["redis"] = "unhealthy"
        health_status["status"] = "degraded"

    # Check Database
    try:
        async with db_session() as session:
            await session.execute("SELECT 1")
        health_status["components"]["database"] = "healthy"
    except:
        health_status["components"]["database"] = "unhealthy"
        health_status["status"] = "degraded"

    # Check Qdrant
    try:
        knowledge_engine.qdrant.get_collections()
        health_status["components"]["vector_db"] = "healthy"
    except:
        health_status["components"]["vector_db"] = "unhealthy"
        health_status["status"] = "degraded"

    return health_status

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "enhanced_main:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_config={
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                },
            },
        }
    )
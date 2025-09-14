#!/usr/bin/env python3
"""
ProHunt AI Brain - Production Engine with Notion Integration
Real-time knowledge engine with continuous learning
"""

import os
import json
import asyncio
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

# FastAPI
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

# Import our Notion integration
from notion_integration import NotionKnowledgeEngine

# Gmail integration (placeholder for now)
import imaplib
import email

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChatRequest(BaseModel):
    identifier: str  # email or api_key
    message: str

class SyncRequest(BaseModel):
    source: str  # "notion", "gmail", "all"

class ProductionBrain:
    """Production AI Brain with real knowledge integration"""

    def __init__(self):
        # Team members (same as before)
        self.team_members = {
            "anike@prohunt.ai": {
                "id": "member_1",
                "name": "Anike",
                "role": "founder",
                "api_key": "pk_anike_9d36877f",
                "color": "🔵",
                "stats": {"messages": 0, "knowledge_added": 0}
            },
            "teammate1@prohunt.ai": {
                "id": "member_2",
                "name": "Teammate 1",
                "role": "developer",
                "api_key": "pk_dev1_cea099a8",
                "color": "🟢",
                "stats": {"messages": 0, "knowledge_added": 0}
            },
            "teammate2@prohunt.ai": {
                "id": "member_3",
                "name": "Teammate 2",
                "role": "product",
                "api_key": "pk_prod_d6e4a9b6",
                "color": "🟡",
                "stats": {"messages": 0, "knowledge_added": 0}
            }
        }

        # Initialize Notion integration
        self.notion_engine = NotionKnowledgeEngine()

        # Knowledge cache
        self.knowledge_cache = {}
        self.conversations = {}

        # Sync status
        self.sync_status = {
            "notion": {"last_sync": None, "status": "pending"},
            "gmail": {"last_sync": None, "status": "pending"}
        }

    def identify_member(self, identifier: str) -> Optional[Dict]:
        """Identify team member by email or API key"""
        if identifier in self.team_members:
            return self.team_members[identifier]

        for email, member in self.team_members.items():
            if member["api_key"] == identifier:
                return member

        return None

    async def process_message(self, member_identifier: str, message: str) -> Dict:
        """Process message with real Notion context"""
        member = self.identify_member(member_identifier)

        if not member:
            return {
                "error": "Unknown team member",
                "available_members": list(self.team_members.keys())
            }

        # Track the message
        member["stats"]["messages"] += 1
        timestamp = datetime.now().isoformat()

        # Store conversation
        conv_id = f"conv_{member['id']}_{timestamp}"
        self.conversations[conv_id] = {
            "member": member,
            "message": message,
            "timestamp": timestamp
        }

        # Generate response with Notion context
        response = await self._generate_intelligent_response(member, message)

        return {
            "member": f"{member['color']} {member['name']} ({member['role']})",
            "message": message,
            "response": response["answer"],
            "sources": response.get("sources", []),
            "conversation_id": conv_id,
            "your_stats": member["stats"],
            "knowledge_used": response.get("context_used", 0)
        }

    async def _generate_intelligent_response(self, member: Dict, message: str) -> Dict:
        """Generate response using Notion knowledge base"""

        # First, try to get context from Notion
        notion_response = await self.notion_engine.answer_with_context(
            message,
            user_role=member["role"]
        )

        # If we have good Notion context, use it
        if notion_response["context_used"] > 100:
            return notion_response

        # Otherwise, fall back to our built-in knowledge
        msg_lower = message.lower()

        # Check for specific keywords
        if "sync" in msg_lower or "update" in msg_lower:
            return {
                "answer": f"""📊 Knowledge Base Status:

**Notion Integration:**
• Status: {self.sync_status['notion']['status']}
• Last Sync: {self.sync_status['notion']['last_sync'] or 'Never'}
• Documents in Knowledge Base: {self.notion_engine.get_stats()['collection_size']}

**Gmail Integration:**
• Status: {self.sync_status['gmail']['status']}
• Last Sync: {self.sync_status['gmail']['last_sync'] or 'Never'}

To sync now, use the /sync endpoint or ask me to "sync notion" or "sync gmail".""",
                "sources": [],
                "context_used": 0
            }

        # Default to Notion search
        return notion_response

    async def sync_notion(self) -> Dict:
        """Sync all content from Notion"""
        logger.info("Starting Notion sync...")
        self.sync_status["notion"]["status"] = "syncing"

        try:
            stats = await self.notion_engine.sync_all_content()
            self.sync_status["notion"]["last_sync"] = datetime.now().isoformat()
            self.sync_status["notion"]["status"] = "completed"

            return {
                "status": "success",
                "stats": stats,
                "message": f"Successfully synced {stats['pages_processed']} pages and {stats['databases_processed']} databases"
            }

        except Exception as e:
            self.sync_status["notion"]["status"] = "error"
            logger.error(f"Notion sync failed: {e}")
            return {
                "status": "error",
                "message": str(e)
            }

    async def sync_gmail(self) -> Dict:
        """Sync emails from Gmail (placeholder)"""
        # This would connect to Gmail API and pull emails
        # For now, just return a placeholder
        return {
            "status": "pending",
            "message": "Gmail integration coming soon"
        }

    def get_knowledge_stats(self) -> Dict:
        """Get current knowledge base statistics"""
        notion_stats = self.notion_engine.get_stats()

        return {
            "notion": {
                "pages": notion_stats.get("pages_processed", 0),
                "databases": notion_stats.get("databases_processed", 0),
                "embeddings": notion_stats.get("total_embeddings", 0),
                "last_sync": self.sync_status["notion"]["last_sync"]
            },
            "gmail": {
                "emails": 0,  # Placeholder
                "last_sync": self.sync_status["gmail"]["last_sync"]
            },
            "total_conversations": len(self.conversations),
            "team_activity": self._get_team_activity()
        }

    def _get_team_activity(self) -> Dict:
        """Get team activity summary"""
        activity = {
            "active_members": [],
            "total_messages": 0,
            "total_knowledge_added": 0
        }

        for email, member in self.team_members.items():
            if member["stats"]["messages"] > 0:
                activity["active_members"].append({
                    "name": member["name"],
                    "color": member["color"],
                    "messages": member["stats"]["messages"],
                    "knowledge_added": member["stats"]["knowledge_added"]
                })
                activity["total_messages"] += member["stats"]["messages"]
                activity["total_knowledge_added"] += member["stats"]["knowledge_added"]

        return activity

# Create FastAPI app
def create_production_api():
    app = FastAPI(title="ProHunt AI Brain - Production Engine")

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Initialize brain
    brain = ProductionBrain()

    @app.get("/")
    def root():
        return {
            "service": "ProHunt AI Brain - Production Engine",
            "status": "operational",
            "features": [
                "Notion Integration",
                "Gmail Integration (coming soon)",
                "Vector Search",
                "Team Differentiation",
                "Continuous Learning"
            ],
            "team_members": [
                {
                    "email": email,
                    "name": member["name"],
                    "role": member["role"],
                    "color": member["color"]
                }
                for email, member in brain.team_members.items()
            ]
        }

    @app.post("/chat")
    async def chat(request: ChatRequest):
        """Chat endpoint with Notion knowledge"""
        result = await brain.process_message(request.identifier, request.message)

        if "error" in result:
            raise HTTPException(status_code=401, detail=result["error"])

        return result

    @app.post("/sync")
    async def sync(request: SyncRequest, background_tasks: BackgroundTasks):
        """Sync knowledge from external sources"""
        if request.source == "notion":
            # Run sync in background
            background_tasks.add_task(brain.sync_notion)
            return {"message": "Notion sync started in background"}

        elif request.source == "gmail":
            background_tasks.add_task(brain.sync_gmail)
            return {"message": "Gmail sync started in background"}

        elif request.source == "all":
            background_tasks.add_task(brain.sync_notion)
            background_tasks.add_task(brain.sync_gmail)
            return {"message": "Full sync started in background"}

        else:
            raise HTTPException(status_code=400, detail="Invalid source")

    @app.get("/sync/status")
    async def sync_status():
        """Get sync status"""
        return brain.sync_status

    @app.get("/knowledge/stats")
    async def knowledge_stats():
        """Get knowledge base statistics"""
        return brain.get_knowledge_stats()

    @app.get("/knowledge/search")
    async def search_knowledge(query: str, limit: int = 5):
        """Search knowledge base"""
        results = await brain.notion_engine.search(query, n_results=limit)
        return {
            "query": query,
            "results": results,
            "total": len(results)
        }

    @app.post("/notion/sync-now")
    async def sync_notion_now():
        """Trigger immediate Notion sync"""
        result = await brain.sync_notion()
        return result

    @app.get("/team/activity")
    def team_activity():
        """Get team activity dashboard"""
        return brain._get_team_activity()

    return app

if __name__ == "__main__":
    import uvicorn

    # Fix encoding for Windows
    import sys
    if sys.platform == "win32":
        import locale
        locale.setlocale(locale.LC_ALL, '')
        sys.stdout.reconfigure(encoding='utf-8')

    print("""
    ╔══════════════════════════════════════════════╗
    ║  ProHunt AI Brain - Production Engine       ║
    ║  With Real Notion Integration               ║
    ╚══════════════════════════════════════════════╝
    """)

    app = create_production_api()

    print("🚀 Starting Production Engine...")
    print("📍 Access at: http://localhost:8000")
    print("📚 API Docs: http://localhost:8000/docs")
    print("\n⚡ Features:")
    print("  • Real Notion integration")
    print("  • Vector search with ChromaDB")
    print("  • Team member differentiation")
    print("  • Continuous learning pipeline")
    print("\n💡 First time? Run /notion/sync-now to sync your Notion workspace!")

    uvicorn.run(app, host="0.0.0.0", port=8000)
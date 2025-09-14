#!/usr/bin/env python3
"""
ProHunt AI Brain - Local Startup Script
Simplified version for immediate testing with team member tracking
"""

import os
import sys
import json
import hashlib
import asyncio
from datetime import datetime
from typing import Dict, List, Optional
from pathlib import Path

# Import Intelligent Notion Agent
try:
    from intelligent_notion_agent import IntelligentNotionAgent
    NOTION_AVAILABLE = True
except ImportError:
    NOTION_AVAILABLE = False

# Import internet search
try:
    from duckduckgo_search import DDGS
    INTERNET_AVAILABLE = True
except ImportError:
    INTERNET_AVAILABLE = False

# Import fuzzy matching
try:
    from rapidfuzz import fuzz, process
    FUZZY_AVAILABLE = True
except ImportError:
    FUZZY_AVAILABLE = False

# Simplified in-memory storage for local testing
class LocalBrain:
    def __init__(self):
        self.conversations = {}
        self.knowledge_base = []
        self.team_members = {}
        self.active_sessions = {}

        # Initialize with team members
        self._init_team_members()

        # Initialize Intelligent Notion Agent if available
        self.notion = None
        if NOTION_AVAILABLE:
            try:
                # Initialize without auto-sync for faster startup
                self.notion = IntelligentNotionAgent(auto_sync=False)
                print("🤖 Intelligent Notion Agent initialized (lazy loading)")
                print("📊 Will fetch Notion data on first query")
            except Exception as e:
                print(f"⚠️ Notion connection failed: {e}")

    def _init_team_members(self):
        """Initialize your team members"""
        self.team_members = {
            "anike@prohunt.ai": {
                "id": "member_1",
                "name": "Anike",
                "role": "founder",
                "api_key": "pk_anike_" + hashlib.md5(b"anike").hexdigest()[:8],
                "color": "🔵",  # Blue for Anike
                "stats": {"messages": 0, "knowledge_added": 0}
            },
            "teammate1@prohunt.ai": {
                "id": "member_2",
                "name": "Teammate 1",
                "role": "developer",
                "api_key": "pk_dev1_" + hashlib.md5(b"dev1").hexdigest()[:8],
                "color": "🟢",  # Green for Teammate 1
                "stats": {"messages": 0, "knowledge_added": 0}
            },
            "teammate2@prohunt.ai": {
                "id": "member_3",
                "name": "Teammate 2",
                "role": "product",
                "api_key": "pk_prod_" + hashlib.md5(b"prod").hexdigest()[:8],
                "color": "🟡",  # Yellow for Teammate 2
                "stats": {"messages": 0, "knowledge_added": 0}
            }
        }

    def identify_member(self, identifier: str) -> Optional[Dict]:
        """Identify team member by email or API key"""
        # Check by email
        if identifier in self.team_members:
            return self.team_members[identifier]

        # Check by API key
        for email, member in self.team_members.items():
            if member["api_key"] == identifier:
                return member

        return None

    def process_message(self, member_identifier: str, message: str) -> Dict:
        """Process message from identified team member"""
        member = self.identify_member(member_identifier)

        if not member:
            return {
                "error": "Unknown team member. Please use your email or API key.",
                "available_members": list(self.team_members.keys())
            }

        # Track the message
        member["stats"]["messages"] += 1
        timestamp = datetime.now().isoformat()

        # Store conversation with member attribution
        conv_id = f"conv_{member['id']}_{timestamp}"
        self.conversations[conv_id] = {
            "member": member,
            "message": message,
            "timestamp": timestamp
        }

        # Generate personalized response
        response = self._generate_response(member, message)

        return {
            "member": f"{member['color']} {member['name']} ({member['role']})",
            "message": message,
            "response": response,
            "conversation_id": conv_id,
            "your_stats": member["stats"],
            "team_activity": self.get_team_activity()
        }

    def _generate_response(self, member: Dict, message: str) -> str:
        """Generate INTELLIGENT responses with ACTUAL Notion content"""

        response = ""

        # 1. Search Notion first
        if self.notion:
            # Trigger first sync if needed
            if not self.notion.all_content['last_sync']:
                print("🚀 First query - syncing Notion data...")
                self.notion.fetch_everything()
                print(f"✅ Loaded {self.notion.all_content['total_items']} items")

            query_lower = message.lower()
            found_content = False

            # INTELLIGENT QUERY UNDERSTANDING
            # Specific document reading requests (PRIORITY)
            read_keywords = ["read", "show me the", "full", "complete", "entire", "details of", "content of"]
            is_reading_request = any(keyword in query_lower for keyword in read_keywords) and not any(phrase in query_lower for phrase in ["show me everything", "show all"])

            # Meta queries about the workspace itself
            is_meta_query = any(phrase in query_lower for phrase in [
                "what's in", "whats in", "what is in",
                "show me everything", "show everything", "show all",
                "list all", "overview", "summary"
            ]) and any(word in query_lower for word in ["notion", "workspace", "everything", "all"])

            # Document queries (general)
            is_document_query = any(word in query_lower for word in ["document", "tell", "those"])

            # PRIORITY: Check for specific document reading first
            if is_reading_request:
                # Handle specific document reading
                pass  # Will be handled in the search section below

            # Check if asking about what's in Notion or for documents
            elif is_meta_query or is_document_query:

                # If asking for specific documents after overview
                if "document" in query_lower or "those" in query_lower or "tell" in query_lower:
                    response = "# 📚 Your ProHunt Documents\n\n"

                    # Show all important pages with actual content
                    key_pages = []
                    for page in self.notion.all_content["pages"]:
                        if page["title"] and len(page["title"].strip()) > 2:  # Skip empty titles
                            key_pages.append(page)

                    # Group by importance
                    strategy_pages = []
                    product_pages = []
                    other_pages = []

                    for page in key_pages:
                        title_lower = page["title"].lower()
                        if any(k in title_lower for k in ["business", "plan", "strategy", "gtm", "positioning"]):
                            strategy_pages.append(page)
                        elif any(k in title_lower for k in ["product", "mvp", "pitch", "marketing"]):
                            product_pages.append(page)
                        else:
                            other_pages.append(page)

                    # Show strategy documents with clean Markdown
                    if strategy_pages:
                        response += "## 🎯 Strategy Documents\n\n"
                        for page in strategy_pages[:5]:
                            response += f"### {page['title']}\n\n"
                            if page.get("content"):
                                # Get actual text content with proper formatting
                                content_shown = 0
                                for block in page["content"][:5]:
                                    if "text" in block and block["text"]:
                                        text = block["text"].strip()
                                        if text:
                                            # Format based on block type
                                            if block.get("type") == "heading_1":
                                                response += f"#### {text}\n\n"
                                            elif block.get("type") == "heading_2":
                                                response += f"##### {text}\n\n"
                                            elif block.get("type") in ["bulleted_list_item", "numbered_list_item"]:
                                                response += f"- {text}\n"
                                            elif block.get("type") == "to_do":
                                                check = "✅" if block.get("checked", False) else "⬜"
                                                response += f"- {check} {text}\n"
                                            elif block.get("type") == "code":
                                                response += f"```\n{text}\n```\n\n"
                                            elif block.get("type") == "quote":
                                                response += f"> {text}\n\n"
                                            else:
                                                response += f"{text}\n\n"
                                            content_shown += 1

                                if content_shown == 0:
                                    response += "*No text content available*\n\n"
                            response += f"[View in Notion]({page['url']})\n\n---\n\n"

                    # Show product documents with clean Markdown
                    if product_pages:
                        response += "## 🚀 Product Documents\n\n"
                        for page in product_pages[:5]:
                            response += f"### {page['title']}\n\n"
                            if page.get("content"):
                                content_shown = 0
                                for block in page["content"][:5]:
                                    if "text" in block and block["text"]:
                                        text = block["text"].strip()
                                        if text:
                                            if block.get("type") == "heading_1":
                                                response += f"#### {text}\n\n"
                                            elif block.get("type") == "heading_2":
                                                response += f"##### {text}\n\n"
                                            elif block.get("type") in ["bulleted_list_item", "numbered_list_item"]:
                                                response += f"- {text}\n"
                                            elif block.get("type") == "code":
                                                response += f"```\n{text}\n```\n\n"
                                            elif block.get("type") == "quote":
                                                response += f"> {text}\n\n"
                                            else:
                                                response += f"{text}\n\n"
                                            content_shown += 1

                                if content_shown == 0:
                                    response += "*No text content available*\n\n"
                            response += f"[View in Notion]({page['url']})\n\n---\n\n"

                    found_content = True

                # General overview with INTELLIGENT content display
                else:
                    response = "# 📚 Your ProHunt Knowledge Base\n\n"

                    # Get actual statistics
                    total_pages = len(self.notion.all_content["pages"])
                    total_dbs = len(self.notion.all_content["databases"])
                    total_entries = sum(len(db.get('entries', [])) for db in self.notion.all_content["databases"])

                    response += f"I have access to **{total_pages} pages**, **{total_dbs} databases** with **{total_entries} entries** from your Notion workspace.\n\n"

                    # Show databases with ACTUAL names and descriptions
                    if self.notion.all_content["databases"]:
                        response += "## 📊 Your Databases\n\n"
                        for db in self.notion.all_content["databases"]:
                            db_title = db.get("title", "Untitled Database")
                            db_desc = db.get("description", "")
                            entries_count = len(db.get('entries', []))

                            response += f"### {db_title}\n"
                            if db_desc:
                                response += f"*{db_desc}*\n"
                            response += f"Contains **{entries_count} entries**\n\n"

                            # Show sample entries
                            if db.get('entries'):
                                response += "**Sample entries:**\n"
                                for entry in db['entries'][:3]:
                                    entry_title = entry.get('properties', {}).get('title', 'Untitled')
                                    if entry_title and entry_title != 'Untitled':
                                        response += f"- {entry_title}\n"
                                response += "\n"
                        response += "\n"

                    # Show important pages WITH CONTENT PREVIEW
                    response += "## 📄 Key Documents\n\n"

                    # Categorize pages
                    categories = {
                        "Strategy & Planning": [],
                        "Product & Development": [],
                        "Marketing & Growth": [],
                        "Operations": []
                    }

                    for page in self.notion.all_content["pages"]:
                        if page["title"] and len(page["title"].strip()) > 2:
                            title_lower = page["title"].lower()

                            if any(k in title_lower for k in ["business", "plan", "strategy", "positioning"]):
                                categories["Strategy & Planning"].append(page)
                            elif any(k in title_lower for k in ["product", "mvp", "feature", "development"]):
                                categories["Product & Development"].append(page)
                            elif any(k in title_lower for k in ["marketing", "gtm", "growth", "pitch"]):
                                categories["Marketing & Growth"].append(page)
                            elif any(k in title_lower for k in ["playbook", "process", "operations"]):
                                categories["Operations"].append(page)

                    # Display by category with content preview
                    for category, pages in categories.items():
                        if pages:
                            response += f"### {category}\n\n"
                            for page in pages[:3]:  # Show top 3 per category
                                response += f"**{page['title']}**\n"

                                # Show actual content preview
                                if page.get("content"):
                                    content_preview = ""
                                    for block in page["content"][:2]:  # First 2 blocks
                                        if "text" in block and block["text"]:
                                            text = block["text"].strip()
                                            if text and len(text) > 10:
                                                content_preview = text[:150]
                                                if len(text) > 150:
                                                    content_preview += "..."
                                                break

                                    if content_preview:
                                        response += f"> {content_preview}\n"

                                response += "\n"

                    response += "---\n\n"
                    response += "💡 **Tips:**\n"
                    response += "- Ask me to **'read [document name]'** to see full content\n"
                    response += "- Ask **specific questions** about your business\n"
                    response += "- I can **search** across all your documents\n"
                    found_content = True

            # Search through all pages for ACTUAL CONTENT (with fuzzy matching)
            elif not found_content:
                # Check if asking to read/show a specific document
                read_keywords = ["read", "show", "tell me about", "what is", "explain", "give me", "content of", "details"]
                wants_full_content = any(keyword in query_lower for keyword in read_keywords)

                # First try exact match
                for page in self.notion.all_content["pages"]:
                    if query_lower in page["title"].lower() or page["title"].lower() in query_lower:
                        response += f"# 📄 {page['title']}\n\n"

                        # Get ALL content blocks for full reading
                        if page.get("content"):
                            # Get ALL blocks if user wants to read the document
                            blocks_to_show = page["content"] if wants_full_content else page["content"][:15]

                            content_shown = 0
                            for block in blocks_to_show:
                                if "text" in block and block["text"]:
                                    text = block["text"].strip()
                                    if text:
                                        # Apply proper Markdown formatting based on block type
                                        block_type = block.get("type", "paragraph")

                                        if block_type == "heading_1":
                                            response += f"## {text}\n\n"
                                        elif block_type == "heading_2":
                                            response += f"### {text}\n\n"
                                        elif block_type == "heading_3":
                                            response += f"#### {text}\n\n"
                                        elif block_type == "bulleted_list_item":
                                            response += f"- {text}\n"
                                        elif block_type == "numbered_list_item":
                                            response += f"1. {text}\n"
                                        elif block_type == "to_do":
                                            check = "✅" if block.get("checked", False) else "⬜"
                                            response += f"- {check} {text}\n"
                                        elif block_type == "code":
                                            lang = block.get("language", "")
                                            response += f"```{lang}\n{text}\n```\n\n"
                                        elif block_type == "quote":
                                            response += f"> {text}\n\n"
                                        elif block_type == "callout":
                                            response += f"💡 **Note:** {text}\n\n"
                                        elif block_type == "divider":
                                            response += "---\n\n"
                                        else:
                                            # Regular paragraph
                                            response += f"{text}\n\n"

                                        content_shown += 1

                            if content_shown == 0:
                                response += "*This page has no text content*\n\n"
                            elif not wants_full_content and len(page["content"]) > 15:
                                remaining = len(page["content"]) - 15
                                response += f"\n*...and {remaining} more blocks*\n\n"
                                response += "💡 **Tip:** Ask me to 'read' or 'show details' to see the full document.\n\n"
                        else:
                            response += "*No content blocks found in this page*\n\n"

                        response += f"---\n\n[View in Notion]({page['url']})\n"
                        found_content = True
                        break

                # If no exact match and fuzzy matching available, try fuzzy match
                if not found_content and FUZZY_AVAILABLE:
                    page_titles = [page["title"] for page in self.notion.all_content["pages"]]

                    # Find best fuzzy matches
                    fuzzy_matches = process.extract(message, page_titles, scorer=fuzz.partial_ratio, limit=3)

                    # If we have good matches (score > 70), show them
                    good_matches = [match for match in fuzzy_matches if match[1] > 70]

                    if good_matches:
                        response += "# 🔍 Similar Pages Found\n\n"

                        for match_title, score, _ in good_matches:
                            # Find the actual page
                            for page in self.notion.all_content["pages"]:
                                if page["title"] == match_title:
                                    response += f"## 📄 {page['title']}\n"
                                    response += f"*Match confidence: {score}%*\n\n"

                                    # Get content preview with proper formatting
                                    if page.get("content"):
                                        response += "### Preview\n\n"
                                        content_shown = 0
                                        for block in page["content"][:5]:
                                            if "text" in block and block["text"]:
                                                text = block["text"].strip()
                                                if text:
                                                    block_type = block.get("type", "paragraph")
                                                    if block_type in ["heading_1", "heading_2", "heading_3"]:
                                                        response += f"**{text}**\n\n"
                                                    elif block_type in ["bulleted_list_item", "numbered_list_item"]:
                                                        response += f"- {text}\n"
                                                    else:
                                                        response += f"{text}\n\n"
                                                    content_shown += 1

                                        if content_shown == 0:
                                            response += "*No preview available*\n\n"

                                    response += f"[View full document]({page['url']})\n\n"
                                    response += "---\n\n"
                                    found_content = True
                                    break

            # If no exact match, search in content
            if not found_content:
                for page in self.notion.all_content["pages"]:
                    page_content = str(page.get("content", ""))
                    if query_lower in page_content.lower() or query_lower in page["title"].lower():
                        if not response:  # Add header only for first result
                            response += "# 🔎 Search Results\n\n"

                        response += f"## 📄 {page['title']}\n\n"

                        # Find relevant blocks with proper formatting
                        relevant_blocks = []
                        for block in page.get("content", []):
                            if "text" in block and block["text"] and query_lower in block["text"].lower():
                                relevant_blocks.append(block)

                        if relevant_blocks:
                            response += "### Relevant content\n\n"
                            for block in relevant_blocks[:3]:
                                text = block["text"].strip()
                                if text:
                                    # Highlight the matching part
                                    response += f"- {text[:200]}"
                                    if len(text) > 200:
                                        response += "..."
                                    response += "\n"
                            response += "\n"

                        response += f"[View full page]({page['url']})\n\n"
                        response += "---\n\n"
                        found_content = True
                        if len(response) > 2000:
                            response += "*More results available. Please be more specific in your search.*\n"
                            break

        # 2. INTELLIGENT Internet Search - Only for relevant queries
        # Don't search internet for meta queries about the workspace
        should_search_internet = INTERNET_AVAILABLE and not found_content and not is_meta_query

        # Also don't search if it's clearly asking about internal documents
        internal_keywords = ["my", "our", "the business plan", "the product", "our strategy"]
        is_internal_query = any(keyword in query_lower for keyword in internal_keywords)

        if should_search_internet and not is_internal_query:
            try:
                # Use a more intelligent search query
                search_query = message

                # Remove meta words that confuse search
                meta_words = ["show me", "tell me", "what is", "what's", "explain"]
                for meta in meta_words:
                    search_query = search_query.lower().replace(meta, "").strip()

                ddgs = DDGS()
                web_results = ddgs.text(search_query, max_results=3)
                if web_results:
                    if response:
                        response += "\n"
                    response += "## 🌐 Additional Context from Internet\n\n"
                    for i, result in enumerate(web_results, 1):
                        response += f"### {i}. {result['title']}\n\n"
                        response += f"{result['body']}\n\n"
                        response += f"[Source]({result['href']})\n\n"
                        if i < len(web_results):
                            response += "---\n\n"
            except Exception as e:
                print(f"Internet search error: {e}")

        if not response:
            # INTELLIGENT no results message
            response = f"# 🔍 Searching for: '{message}'\n\n"

            # Suggest similar documents
            response += "I couldn't find an exact match. Here are some suggestions:\n\n"

            # Show available documents
            response += "## 📄 Available Documents\n\n"
            key_docs = []
            for page in self.notion.all_content["pages"][:10]:
                if page["title"] and len(page["title"].strip()) > 2:
                    key_docs.append(page["title"])

            if key_docs:
                response += "You might be looking for one of these:\n"
                for doc in key_docs:
                    response += f"- {doc}\n"

            response += "\n## 💡 Try These Queries\n\n"
            response += "- **'Show me everything'** - Overview of all content\n"
            response += "- **'Read [document name]'** - Read specific document\n"
            response += "- **'Search for [keyword]'** - Search across all documents\n"

        return response

    def get_team_activity(self) -> Dict:
        """Get current team activity summary"""
        activity = {
            "active_members": [],
            "total_messages_today": 0,
            "knowledge_contributions": {}
        }

        for email, member in self.team_members.items():
            if member["stats"]["messages"] > 0:
                activity["active_members"].append({
                    "name": member["name"],
                    "color": member["color"],
                    "messages": member["stats"]["messages"]
                })
                activity["total_messages_today"] += member["stats"]["messages"]

        return activity

# Simple CLI interface for testing
async def main():
    print("""
    ╔══════════════════════════════════════════════╗
    ║  ProHunt AI Brain - Local Test Mode         ║
    ║  With Team Member Differentiation           ║
    ╚══════════════════════════════════════════════╝
    """)

    brain = LocalBrain()

    print("📋 Team Members Initialized:")
    for email, member in brain.team_members.items():
        print(f"   {member['color']} {member['name']} ({member['role']})")
        print(f"      Email: {email}")
        print(f"      API Key: {member['api_key']}")

    print("\n" + "="*50)
    print("💡 How to use:")
    print("   1. Enter your email or API key")
    print("   2. Type your message")
    print("   3. See personalized response")
    print("   4. Type 'switch' to change user")
    print("   5. Type 'stats' to see team activity")
    print("   6. Type 'quit' to exit")
    print("="*50 + "\n")

    current_member = None

    while True:
        # Get member identification if not set
        if not current_member:
            identifier = input("👤 Enter your email or API key: ").strip()

            if identifier.lower() == 'quit':
                break

            member = brain.identify_member(identifier)
            if member:
                current_member = identifier
                print(f"\n✅ Logged in as: {member['color']} {member['name']} ({member['role']})\n")
            else:
                print("❌ Unknown member. Available emails:")
                for email in brain.team_members.keys():
                    print(f"   - {email}")
                continue

        # Get message
        member = brain.identify_member(current_member)
        message = input(f"{member['color']} {member['name']}: ").strip()

        # Handle commands
        if message.lower() == 'quit':
            break
        elif message.lower() == 'switch':
            current_member = None
            print("\n🔄 Switching user...\n")
            continue
        elif message.lower() == 'stats':
            activity = brain.get_team_activity()
            print("\n📊 Team Activity:")
            print(f"   Active members: {len(activity['active_members'])}")
            print(f"   Total messages: {activity['total_messages_today']}")
            for member in activity['active_members']:
                print(f"   {member['color']} {member['name']}: {member['messages']} messages")
            print()
            continue

        # Process message
        result = brain.process_message(current_member, message)

        print(f"\n🤖 AI Response:")
        print(result['response'])
        print(f"\n📈 Your stats: {result['your_stats']}")
        print()

# FastAPI version for web interface
def create_api():
    from fastapi import FastAPI, HTTPException
    from fastapi.middleware.cors import CORSMiddleware
    from pydantic import BaseModel

    app = FastAPI(title="ProHunt AI Brain - Team Edition")

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Allow all origins for development
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    brain = LocalBrain()

    class ChatRequest(BaseModel):
        identifier: str  # email or api_key
        message: str

    @app.get("/")
    def root():
        return {
            "service": "ProHunt AI Brain - Local Team Edition",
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
    def chat(request: ChatRequest):
        """Chat endpoint that identifies team member"""
        result = brain.process_message(request.identifier, request.message)

        if "error" in result:
            raise HTTPException(status_code=401, detail=result["error"])

        return result

    @app.get("/team/activity")
    def team_activity():
        """Get team activity dashboard"""
        return brain.get_team_activity()

    @app.get("/member/{identifier}/stats")
    def member_stats(identifier: str):
        """Get specific member statistics"""
        member = brain.identify_member(identifier)
        if not member:
            raise HTTPException(status_code=404, detail="Member not found")

        return {
            "member": member,
            "conversations": [
                conv for conv in brain.conversations.values()
                if conv["member"]["id"] == member["id"]
            ]
        }

    return app

if __name__ == "__main__":
    # Fix encoding for Windows
    if sys.platform == "win32":
        import locale
        locale.setlocale(locale.LC_ALL, '')
        sys.stdout.reconfigure(encoding='utf-8')

    # Check if we should run API or CLI
    if len(sys.argv) > 1 and sys.argv[1] == "api":
        # Run as API
        import uvicorn
        app = create_api()
        print("Starting API server with team tracking...")
        print("Access at: http://localhost:8000")
        print("API Docs: http://localhost:8000/docs")
        uvicorn.run(app, host="0.0.0.0", port=8000)
    else:
        # Run as CLI
        asyncio.run(main())
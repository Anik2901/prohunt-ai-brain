"""
Notion Integration for ProHunt AI Brain
Syncs knowledge from Notion databases and pages
"""

from typing import List, Dict, Optional, Any
from datetime import datetime, timedelta
import asyncio
import hashlib
from enum import Enum
from notion_client import AsyncClient
import json

class NotionContentType(Enum):
    PAGE = "page"
    DATABASE = "database"
    BLOCK = "block"

class NotionIntegration:
    """
    Production-grade Notion integration with incremental sync
    """

    def __init__(self, api_key: str, knowledge_engine=None):
        self.client = AsyncClient(auth=api_key)
        self.knowledge_engine = knowledge_engine
        self.sync_state = {}  # Track last sync times
        self.page_cache = {}  # Cache for performance

    async def sync_workspace(self, database_ids: List[str] = None, full_sync: bool = False):
        """
        Sync entire workspace or specific databases
        """
        results = {
            "pages_synced": 0,
            "databases_synced": 0,
            "errors": [],
            "new_content": []
        }

        try:
            # If specific databases provided, sync those
            if database_ids:
                for db_id in database_ids:
                    db_results = await self._sync_database(db_id, full_sync)
                    results["pages_synced"] += db_results["pages_synced"]
                    results["new_content"].extend(db_results["content"])
                results["databases_synced"] = len(database_ids)
            else:
                # Sync all accessible content
                search_results = await self.client.search()

                for result in search_results["results"]:
                    if result["object"] == "database":
                        db_results = await self._sync_database(result["id"], full_sync)
                        results["pages_synced"] += db_results["pages_synced"]
                        results["databases_synced"] += 1
                    elif result["object"] == "page":
                        page_content = await self._process_page(result["id"])
                        if page_content:
                            results["new_content"].append(page_content)
                            results["pages_synced"] += 1

        except Exception as e:
            results["errors"].append(f"Workspace sync error: {str(e)}")

        # Update sync state
        self.sync_state["last_sync"] = datetime.now().isoformat()
        self.sync_state["full_sync"] = full_sync

        return results

    async def _sync_database(self, database_id: str, full_sync: bool = False) -> Dict:
        """
        Sync a specific Notion database
        """
        results = {
            "pages_synced": 0,
            "content": [],
            "errors": []
        }

        try:
            # Get database metadata
            database = await self.client.databases.retrieve(database_id)
            db_title = self._extract_title(database.get("title", []))

            # Build filter for incremental sync
            filter_params = {}
            if not full_sync and database_id in self.sync_state:
                last_sync = self.sync_state[database_id].get("last_edited")
                if last_sync:
                    filter_params = {
                        "filter": {
                            "timestamp": "last_edited_time",
                            "last_edited_time": {
                                "after": last_sync
                            }
                        }
                    }

            # Query database pages
            pages = await self.client.databases.query(
                database_id=database_id,
                **filter_params
            )

            for page in pages["results"]:
                page_content = await self._process_page(page["id"])
                if page_content:
                    page_content["database"] = db_title
                    results["content"].append(page_content)
                    results["pages_synced"] += 1

                    # Store in knowledge engine if available
                    if self.knowledge_engine:
                        await self._store_in_knowledge_engine(page_content)

            # Update sync state for this database
            self.sync_state[database_id] = {
                "last_edited": datetime.now().isoformat(),
                "pages_synced": results["pages_synced"]
            }

        except Exception as e:
            results["errors"].append(f"Database {database_id} error: {str(e)}")

        return results

    async def _process_page(self, page_id: str) -> Optional[Dict]:
        """
        Extract content from a Notion page
        """
        try:
            # Check cache first
            cache_key = f"page_{page_id}"
            if cache_key in self.page_cache:
                cached = self.page_cache[cache_key]
                # Use cache if less than 1 hour old
                if datetime.now() - cached["cached_at"] < timedelta(hours=1):
                    return cached["content"]

            # Retrieve page
            page = await self.client.pages.retrieve(page_id)

            # Extract properties
            properties = self._extract_properties(page.get("properties", {}))

            # Get page content blocks
            blocks = await self.client.blocks.children.list(page_id)
            content = await self._extract_blocks_content(blocks["results"])

            # Build structured content
            page_content = {
                "id": page_id,
                "title": properties.get("title", "Untitled"),
                "properties": properties,
                "content": content,
                "url": page.get("url"),
                "created_time": page.get("created_time"),
                "last_edited_time": page.get("last_edited_time"),
                "source": "notion"
            }

            # Cache the content
            self.page_cache[cache_key] = {
                "content": page_content,
                "cached_at": datetime.now()
            }

            return page_content

        except Exception as e:
            print(f"Error processing page {page_id}: {e}")
            return None

    async def _extract_blocks_content(self, blocks: List) -> str:
        """
        Extract text content from Notion blocks
        """
        content_parts = []

        for block in blocks:
            block_type = block.get("type")

            # Handle different block types
            if block_type == "paragraph":
                text = self._extract_text(block.get("paragraph", {}).get("rich_text", []))
                if text:
                    content_parts.append(text)

            elif block_type == "heading_1":
                text = self._extract_text(block.get("heading_1", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"# {text}")

            elif block_type == "heading_2":
                text = self._extract_text(block.get("heading_2", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"## {text}")

            elif block_type == "heading_3":
                text = self._extract_text(block.get("heading_3", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"### {text}")

            elif block_type == "bulleted_list_item":
                text = self._extract_text(block.get("bulleted_list_item", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"• {text}")

            elif block_type == "numbered_list_item":
                text = self._extract_text(block.get("numbered_list_item", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"- {text}")

            elif block_type == "toggle":
                text = self._extract_text(block.get("toggle", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"▸ {text}")

            elif block_type == "code":
                code = self._extract_text(block.get("code", {}).get("rich_text", []))
                language = block.get("code", {}).get("language", "")
                if code:
                    content_parts.append(f"```{language}\n{code}\n```")

            elif block_type == "callout":
                text = self._extract_text(block.get("callout", {}).get("rich_text", []))
                icon = block.get("callout", {}).get("icon", {}).get("emoji", "💡")
                if text:
                    content_parts.append(f"{icon} {text}")

            elif block_type == "quote":
                text = self._extract_text(block.get("quote", {}).get("rich_text", []))
                if text:
                    content_parts.append(f"> {text}")

            elif block_type == "divider":
                content_parts.append("---")

            # Handle child blocks recursively
            if block.get("has_children"):
                children = await self.client.blocks.children.list(block["id"])
                child_content = await self._extract_blocks_content(children["results"])
                if child_content:
                    content_parts.append(child_content)

        return "\n\n".join(content_parts)

    def _extract_text(self, rich_text_array: List) -> str:
        """
        Extract plain text from Notion rich text array
        """
        text_parts = []
        for text_obj in rich_text_array:
            if text_obj.get("type") == "text":
                text_parts.append(text_obj.get("text", {}).get("content", ""))
        return "".join(text_parts)

    def _extract_title(self, title_array: List) -> str:
        """
        Extract title from Notion title property
        """
        return self._extract_text(title_array) if title_array else "Untitled"

    def _extract_properties(self, properties: Dict) -> Dict:
        """
        Extract and simplify Notion properties
        """
        simplified = {}

        for key, value in properties.items():
            prop_type = value.get("type")

            if prop_type == "title":
                simplified["title"] = self._extract_text(value.get("title", []))
            elif prop_type == "rich_text":
                simplified[key] = self._extract_text(value.get("rich_text", []))
            elif prop_type == "number":
                simplified[key] = value.get("number")
            elif prop_type == "select":
                select = value.get("select")
                if select:
                    simplified[key] = select.get("name")
            elif prop_type == "multi_select":
                simplified[key] = [s.get("name") for s in value.get("multi_select", [])]
            elif prop_type == "date":
                date = value.get("date")
                if date:
                    simplified[key] = date.get("start")
            elif prop_type == "checkbox":
                simplified[key] = value.get("checkbox")
            elif prop_type == "url":
                simplified[key] = value.get("url")
            elif prop_type == "email":
                simplified[key] = value.get("email")
            elif prop_type == "phone_number":
                simplified[key] = value.get("phone_number")
            elif prop_type == "status":
                status = value.get("status")
                if status:
                    simplified[key] = status.get("name")

        return simplified

    async def _store_in_knowledge_engine(self, content: Dict):
        """
        Store Notion content in the knowledge engine
        """
        if not self.knowledge_engine:
            return

        from ..knowledge_engine import SourceType

        # Prepare content for storage
        full_content = f"""
Title: {content.get('title', 'Untitled')}
Database: {content.get('database', 'None')}
Properties: {json.dumps(content.get('properties', {}), indent=2)}

Content:
{content.get('content', '')}
"""

        metadata = {
            "notion_id": content["id"],
            "url": content.get("url"),
            "created": content.get("created_time"),
            "updated": content.get("last_edited_time"),
            "database": content.get("database"),
            "properties": content.get("properties", {})
        }

        await self.knowledge_engine.add_knowledge(
            content=full_content,
            source_type=SourceType.INTERNAL,
            metadata=metadata
        )

    async def search_content(self, query: str, limit: int = 10) -> List[Dict]:
        """
        Search Notion content
        """
        try:
            results = await self.client.search(
                query=query,
                page_size=limit
            )

            processed_results = []
            for result in results["results"]:
                if result["object"] == "page":
                    page_content = await self._process_page(result["id"])
                    if page_content:
                        processed_results.append(page_content)

            return processed_results

        except Exception as e:
            print(f"Search error: {e}")
            return []

    async def monitor_changes(self, callback, poll_interval: int = 300):
        """
        Monitor Notion for changes (polling-based)
        """
        while True:
            try:
                # Get list of databases to monitor
                databases = list(self.sync_state.keys())

                for db_id in databases:
                    if db_id != "last_sync":  # Skip metadata keys
                        results = await self._sync_database(db_id, full_sync=False)

                        if results["pages_synced"] > 0:
                            # Trigger callback with new content
                            await callback(results["content"])

                # Wait before next poll
                await asyncio.sleep(poll_interval)

            except Exception as e:
                print(f"Monitoring error: {e}")
                await asyncio.sleep(poll_interval)
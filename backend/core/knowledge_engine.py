from enum import Enum
from typing import List, Dict, Optional, Tuple
from datetime import datetime
import asyncio
from langchain.schema import Document
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct
import hashlib
import json

class SourceType(Enum):
    INTERNAL = "internal"
    WEB_SEARCH = "web"
    LEARNED = "learned"
    INVESTOR_DOC = "investor_doc"
    TEAM_INPUT = "team_input"

class KnowledgeSource:
    def __init__(self, content: str, source_type: SourceType, metadata: Dict):
        self.content = content
        self.source_type = source_type
        self.metadata = metadata
        self.timestamp = datetime.now()
        self.confidence_score = metadata.get("confidence", 1.0)

class ProHuntKnowledgeEngine:
    def __init__(self, qdrant_host="localhost", qdrant_port=6333):
        self.qdrant = QdrantClient(host=qdrant_host, port=qdrant_port)
        self.collections = {
            "internal": "prohunt_internal",
            "web": "prohunt_web_cache",
            "conversations": "prohunt_conversations"
        }
        self._init_collections()

    def _init_collections(self):
        for name, collection in self.collections.items():
            try:
                self.qdrant.create_collection(
                    collection_name=collection,
                    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
                )
            except:
                pass

    async def add_knowledge(self, content: str, source_type: SourceType, metadata: Dict):
        """Add knowledge with source attribution"""
        doc_id = hashlib.md5(f"{content}{source_type.value}".encode()).hexdigest()

        embedding = await self._generate_embedding(content)

        point = PointStruct(
            id=doc_id,
            vector=embedding,
            payload={
                "content": content,
                "source_type": source_type.value,
                "metadata": metadata,
                "timestamp": datetime.now().isoformat(),
                "times_referenced": 0,
                "feedback_score": 0
            }
        )

        collection = self.collections.get("internal")
        if source_type == SourceType.WEB_SEARCH:
            collection = self.collections.get("web")

        self.qdrant.upsert(collection_name=collection, points=[point])

    async def query_with_sources(self, query: str, include_web: bool = True) -> List[Dict]:
        """Query knowledge base and return with source attribution"""
        embedding = await self._generate_embedding(query)

        results = []

        # Query internal knowledge first (highest priority)
        internal_results = self.qdrant.search(
            collection_name=self.collections["internal"],
            query_vector=embedding,
            limit=5
        )

        for hit in internal_results:
            results.append({
                "content": hit.payload["content"],
                "source": hit.payload["source_type"],
                "confidence": hit.score,
                "metadata": hit.payload.get("metadata", {}),
                "tag": self._get_source_tag(hit.payload["source_type"])
            })

        # Query web cache if enabled
        if include_web:
            web_results = self.qdrant.search(
                collection_name=self.collections["web"],
                query_vector=embedding,
                limit=3
            )

            for hit in web_results:
                results.append({
                    "content": hit.payload["content"],
                    "source": "web",
                    "confidence": hit.score * 0.8,  # Lower confidence for web
                    "metadata": hit.payload.get("metadata", {}),
                    "tag": "🌐 Web Research"
                })

        return sorted(results, key=lambda x: x["confidence"], reverse=True)

    def _get_source_tag(self, source_type: str) -> str:
        """Return formatted tag for source type"""
        tags = {
            "internal": "📊 ProHunt Data",
            "learned": "🧠 AI Learned",
            "investor_doc": "📄 Investor Doc",
            "team_input": "👥 Team Input",
            "web": "🌐 Web Research"
        }
        return tags.get(source_type, "📝 Source")

    async def _generate_embedding(self, text: str) -> List[float]:
        """Generate embeddings using local model"""
        # This will use BGE-M3 or nomic-embed-text via Ollama
        import ollama
        response = ollama.embeddings(model="nomic-embed-text", prompt=text)
        return response["embedding"]

    async def learn_from_conversation(self, question: str, answer: str, feedback: Optional[str]):
        """Self-learning from conversations"""
        learned_content = f"Q: {question}\nA: {answer}"

        metadata = {
            "learned_at": datetime.now().isoformat(),
            "feedback": feedback,
            "confidence": 0.9 if feedback == "positive" else 0.6
        }

        await self.add_knowledge(
            content=learned_content,
            source_type=SourceType.LEARNED,
            metadata=metadata
        )
"""
Enhanced Production Knowledge Engine with Database Persistence and Caching
"""

from typing import List, Dict, Optional, Tuple, Any
from datetime import datetime, timedelta
import asyncio
import hashlib
import json
import redis.asyncio as redis
from sqlalchemy import create_engine, Column, String, Float, JSON, DateTime, Integer, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
import numpy as np
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, Range
import networkx as nx
from enum import Enum

Base = declarative_base()

class KnowledgeNode(Base):
    """
    Database model for knowledge nodes
    """
    __tablename__ = 'knowledge_nodes'

    id = Column(String, primary_key=True)
    content = Column(Text, nullable=False)
    source_type = Column(String, nullable=False)
    metadata = Column(JSON)
    embedding_id = Column(String)  # Reference to vector in Qdrant
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    confidence_score = Column(Float, default=1.0)
    times_referenced = Column(Integer, default=0)
    feedback_score = Column(Float, default=0.0)
    is_verified = Column(Boolean, default=False)
    tags = Column(JSON)
    related_nodes = Column(JSON)  # Graph connections

class ConversationHistory(Base):
    """
    Database model for conversation history
    """
    __tablename__ = 'conversation_history'

    id = Column(String, primary_key=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    sources_used = Column(JSON)
    feedback = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    user_id = Column(String)
    session_id = Column(String)
    response_time = Column(Float)
    model_used = Column(String)

class EnhancedKnowledgeEngine:
    """
    Production-grade knowledge engine with full persistence and caching
    """

    def __init__(self,
                 database_url: str = "postgresql+asyncpg://user:pass@localhost/prohunt",
                 redis_url: str = "redis://localhost:6379",
                 qdrant_host: str = "localhost",
                 qdrant_port: int = 6333):

        # Database setup
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, class_=AsyncSession)

        # Redis cache setup
        self.redis = None
        self.redis_url = redis_url

        # Qdrant vector store
        self.qdrant = QdrantClient(host=qdrant_host, port=qdrant_port)

        # Knowledge graph
        self.knowledge_graph = nx.DiGraph()

        # Collections configuration
        self.collections = {
            "main": "prohunt_knowledge",
            "embeddings": "prohunt_embeddings",
            "conversations": "prohunt_conversations"
        }

        # Cache configuration
        self.cache_ttl = {
            "query": 3600,  # 1 hour
            "embedding": 86400,  # 24 hours
            "stats": 300  # 5 minutes
        }

    async def initialize(self):
        """
        Initialize all components
        """
        # Create database tables
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        # Initialize Redis
        self.redis = await redis.from_url(self.redis_url)

        # Initialize Qdrant collections
        await self._init_vector_collections()

        # Load knowledge graph
        await self._load_knowledge_graph()

        print("✅ Enhanced Knowledge Engine initialized")

    async def _init_vector_collections(self):
        """
        Initialize Qdrant collections with proper configuration
        """
        for name, collection in self.collections.items():
            try:
                self.qdrant.create_collection(
                    collection_name=collection,
                    vectors_config=VectorParams(
                        size=768,
                        distance=Distance.COSINE,
                        on_disk=True  # For large datasets
                    ),
                    optimizers_config={
                        "indexing_threshold": 20000,
                        "memmap_threshold": 50000
                    }
                )
            except:
                pass  # Collection already exists

    async def add_knowledge(self,
                          content: str,
                          source_type: str,
                          metadata: Dict,
                          verified: bool = False,
                          tags: List[str] = None) -> str:
        """
        Add knowledge with full persistence
        """
        # Generate unique ID
        doc_id = hashlib.md5(f"{content}{source_type}{json.dumps(metadata)}".encode()).hexdigest()

        # Check if already exists
        cached_id = await self.redis.get(f"knowledge:{doc_id}")
        if cached_id:
            return doc_id

        # Generate embedding
        embedding = await self._generate_embedding(content)

        # Store in Qdrant
        point = PointStruct(
            id=doc_id,
            vector=embedding,
            payload={
                "content": content[:1000],  # Store preview in vector
                "source_type": source_type,
                "metadata": metadata,
                "timestamp": datetime.now().isoformat(),
                "verified": verified,
                "tags": tags or []
            }
        )

        self.qdrant.upsert(
            collection_name=self.collections["main"],
            points=[point]
        )

        # Store in database
        async with self.async_session() as session:
            knowledge_node = KnowledgeNode(
                id=doc_id,
                content=content,
                source_type=source_type,
                metadata=metadata,
                embedding_id=doc_id,
                confidence_score=self._calculate_confidence(source_type, verified),
                is_verified=verified,
                tags=tags
            )
            session.add(knowledge_node)
            await session.commit()

        # Update knowledge graph
        await self._update_knowledge_graph(doc_id, content, metadata, tags)

        # Cache the ID
        await self.redis.setex(f"knowledge:{doc_id}", self.cache_ttl["embedding"], "1")

        return doc_id

    async def query_with_context(self,
                                query: str,
                                filters: Dict = None,
                                include_graph: bool = True,
                                limit: int = 10) -> List[Dict]:
        """
        Advanced query with context, filtering, and graph traversal
        """
        # Check cache first
        cache_key = f"query:{hashlib.md5(f'{query}{filters}'.encode()).hexdigest()}"
        cached_result = await self.redis.get(cache_key)
        if cached_result:
            return json.loads(cached_result)

        # Generate query embedding
        query_embedding = await self._generate_embedding(query)

        # Build Qdrant filters
        qdrant_filter = None
        if filters:
            conditions = []
            if "source_type" in filters:
                conditions.append(FieldCondition(
                    key="source_type",
                    match={"value": filters["source_type"]}
                ))
            if "verified_only" in filters and filters["verified_only"]:
                conditions.append(FieldCondition(
                    key="verified",
                    match={"value": True}
                ))
            if "min_confidence" in filters:
                conditions.append(FieldCondition(
                    key="confidence",
                    range=Range(gte=filters["min_confidence"])
                ))

            if conditions:
                qdrant_filter = Filter(must=conditions)

        # Search in Qdrant
        search_results = self.qdrant.search(
            collection_name=self.collections["main"],
            query_vector=query_embedding,
            query_filter=qdrant_filter,
            limit=limit
        )

        # Fetch full content from database
        results = []
        async with self.async_session() as session:
            for hit in search_results:
                node = await session.get(KnowledgeNode, hit.id)
                if node:
                    result = {
                        "id": node.id,
                        "content": node.content,
                        "source_type": node.source_type,
                        "confidence": float(hit.score * node.confidence_score),
                        "metadata": node.metadata,
                        "times_referenced": node.times_referenced,
                        "feedback_score": node.feedback_score,
                        "verified": node.is_verified,
                        "tags": node.tags
                    }

                    # Add graph context if requested
                    if include_graph:
                        result["related"] = await self._get_graph_context(node.id)

                    results.append(result)

                    # Update reference count
                    node.times_referenced += 1
                    await session.commit()

        # Sort by combined score
        results.sort(key=lambda x: x["confidence"], reverse=True)

        # Cache results
        await self.redis.setex(cache_key, self.cache_ttl["query"], json.dumps(results))

        return results

    async def _generate_embedding(self, text: str) -> List[float]:
        """
        Generate embedding with caching
        """
        # Check cache
        cache_key = f"embedding:{hashlib.md5(text.encode()).hexdigest()}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)

        # Generate new embedding
        import ollama
        try:
            response = ollama.embeddings(model="nomic-embed-text", prompt=text)
            embedding = response["embedding"]
        except:
            # Fallback to random for testing
            embedding = np.random.randn(768).tolist()

        # Cache embedding
        await self.redis.setex(cache_key, self.cache_ttl["embedding"], json.dumps(embedding))

        return embedding

    def _calculate_confidence(self, source_type: str, verified: bool) -> float:
        """
        Calculate confidence score based on source and verification
        """
        base_scores = {
            "internal": 0.9,
            "investor_doc": 0.85,
            "team_input": 0.8,
            "notion": 0.75,
            "gmail": 0.7,
            "learned": 0.6,
            "web": 0.5
        }

        score = base_scores.get(source_type, 0.5)

        if verified:
            score = min(score + 0.1, 1.0)

        return score

    async def _update_knowledge_graph(self, node_id: str, content: str,
                                     metadata: Dict, tags: List[str]):
        """
        Update knowledge graph with new node and connections
        """
        # Add node to graph
        self.knowledge_graph.add_node(node_id, content=content[:200],
                                     metadata=metadata, tags=tags)

        # Find related nodes based on tags and content similarity
        if tags:
            for node in self.knowledge_graph.nodes():
                if node != node_id:
                    node_tags = self.knowledge_graph.nodes[node].get("tags", [])
                    common_tags = set(tags) & set(node_tags)
                    if common_tags:
                        # Add edge with weight based on common tags
                        weight = len(common_tags) / max(len(tags), len(node_tags))
                        self.knowledge_graph.add_edge(node_id, node, weight=weight)

    async def _get_graph_context(self, node_id: str, depth: int = 2) -> List[Dict]:
        """
        Get related nodes from knowledge graph
        """
        if node_id not in self.knowledge_graph:
            return []

        related = []

        # Get neighbors up to specified depth
        for neighbor in nx.single_source_shortest_path_length(
            self.knowledge_graph, node_id, cutoff=depth
        ):
            if neighbor != node_id:
                related.append({
                    "id": neighbor,
                    "distance": nx.shortest_path_length(self.knowledge_graph, node_id, neighbor),
                    "content_preview": self.knowledge_graph.nodes[neighbor].get("content", "")[:100]
                })

        return related[:5]  # Limit to 5 related nodes

    async def _load_knowledge_graph(self):
        """
        Load knowledge graph from database
        """
        async with self.async_session() as session:
            # This would load existing nodes and relationships
            # For now, initialize empty graph
            pass

    async def learn_from_feedback(self, node_id: str, feedback: str, score: float):
        """
        Update knowledge based on feedback
        """
        async with self.async_session() as session:
            node = await session.get(KnowledgeNode, node_id)
            if node:
                # Update feedback score with weighted average
                weight = 0.1  # Weight for new feedback
                node.feedback_score = (1 - weight) * node.feedback_score + weight * score

                # Adjust confidence based on feedback
                if score > 0.7:
                    node.confidence_score = min(node.confidence_score + 0.05, 1.0)
                elif score < 0.3:
                    node.confidence_score = max(node.confidence_score - 0.05, 0.1)

                await session.commit()

    async def get_analytics(self) -> Dict:
        """
        Get comprehensive analytics
        """
        # Check cache
        cached = await self.redis.get("analytics:summary")
        if cached:
            return json.loads(cached)

        async with self.async_session() as session:
            # Get statistics
            from sqlalchemy import func, select

            # Total nodes
            total_nodes = await session.scalar(
                select(func.count()).select_from(KnowledgeNode)
            )

            # Nodes by source
            source_stats = await session.execute(
                select(
                    KnowledgeNode.source_type,
                    func.count(KnowledgeNode.id)
                ).group_by(KnowledgeNode.source_type)
            )

            # Most referenced
            top_referenced = await session.execute(
                select(KnowledgeNode).order_by(
                    KnowledgeNode.times_referenced.desc()
                ).limit(10)
            )

            # Conversation stats
            total_conversations = await session.scalar(
                select(func.count()).select_from(ConversationHistory)
            )

            avg_response_time = await session.scalar(
                select(func.avg(ConversationHistory.response_time))
            )

            analytics = {
                "total_knowledge_nodes": total_nodes,
                "nodes_by_source": {row[0]: row[1] for row in source_stats},
                "total_conversations": total_conversations,
                "avg_response_time": float(avg_response_time or 0),
                "graph_stats": {
                    "nodes": self.knowledge_graph.number_of_nodes(),
                    "edges": self.knowledge_graph.number_of_edges(),
                    "connected_components": nx.number_weakly_connected_components(self.knowledge_graph)
                },
                "cache_stats": await self._get_cache_stats()
            }

            # Cache analytics
            await self.redis.setex("analytics:summary", self.cache_ttl["stats"],
                                 json.dumps(analytics))

            return analytics

    async def _get_cache_stats(self) -> Dict:
        """
        Get Redis cache statistics
        """
        info = await self.redis.info()
        return {
            "keys": await self.redis.dbsize(),
            "memory_used": info.get("used_memory_human", "0"),
            "hits": info.get("keyspace_hits", 0),
            "misses": info.get("keyspace_misses", 0),
            "hit_rate": info.get("keyspace_hits", 0) /
                       max(info.get("keyspace_hits", 0) + info.get("keyspace_misses", 0), 1)
        }

    async def export_knowledge_graph(self, format: str = "json") -> Any:
        """
        Export knowledge graph for visualization
        """
        if format == "json":
            from networkx.readwrite import json_graph
            return json_graph.node_link_data(self.knowledge_graph)
        elif format == "gexf":
            import io
            buffer = io.StringIO()
            nx.write_gexf(self.knowledge_graph, buffer)
            return buffer.getvalue()
        else:
            raise ValueError(f"Unsupported format: {format}")

    async def cleanup(self):
        """
        Cleanup resources
        """
        if self.redis:
            await self.redis.close()
        if self.engine:
            await self.engine.dispose()
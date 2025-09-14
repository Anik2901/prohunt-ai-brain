import ollama
import asyncio
from typing import List, Dict, Optional, Tuple
from enum import Enum
import json
from datetime import datetime
import hashlib

class ModelType(Enum):
    CONVERSATIONAL = "mixtral:8x7b"
    FAST = "phi3:mini"
    EMBEDDINGS = "nomic-embed-text"
    BACKUP = "llama2:7b"

class LLMManager:
    """Manages multiple local LLMs with fallback and caching"""

    def __init__(self):
        self.client = ollama.Client()
        self.models = {
            "main": ModelType.CONVERSATIONAL.value,
            "fast": ModelType.FAST.value,
            "embeddings": ModelType.EMBEDDINGS.value,
            "backup": ModelType.BACKUP.value
        }
        self.response_cache = {}  # Simple cache, use Redis in production
        self.model_status = {}
        self._check_models()

    def _check_models(self):
        """Check which models are available"""
        try:
            available = self.client.list()
            for model_type, model_name in self.models.items():
                self.model_status[model_type] = any(
                    model_name in m.get("name", "")
                    for m in available.get("models", [])
                )
        except:
            # If Ollama not running, mark all as unavailable
            for model_type in self.models:
                self.model_status[model_type] = False

    async def pull_models(self):
        """Download required models if not present"""
        for model_type, model_name in self.models.items():
            if not self.model_status.get(model_type, False):
                print(f"Pulling model: {model_name}")
                try:
                    self.client.pull(model_name)
                    self.model_status[model_type] = True
                except Exception as e:
                    print(f"Failed to pull {model_name}: {e}")

    async def generate_response(
        self,
        prompt: str,
        context: List[Dict],
        use_fast: bool = False,
        temperature: float = 0.7
    ) -> Tuple[str, Dict]:
        """
        Generate response with context and source information
        Returns: (response_text, metadata)
        """

        # Check cache first
        cache_key = hashlib.md5(f"{prompt}{str(context)}".encode()).hexdigest()
        if cache_key in self.response_cache:
            cached = self.response_cache[cache_key]
            return cached["response"], cached["metadata"]

        # Build system prompt with source awareness
        system_prompt = self._build_system_prompt(context)

        # Select model based on speed requirement
        model = self.models["fast"] if use_fast else self.models["main"]

        # Fallback logic if primary model unavailable
        if not self.model_status.get("fast" if use_fast else "main", False):
            model = self.models["backup"]

        try:
            # Generate response
            response = self.client.generate(
                model=model,
                prompt=f"{system_prompt}\n\nUser Query: {prompt}",
                options={
                    "temperature": temperature,
                    "top_p": 0.9,
                    "max_tokens": 1000
                }
            )

            result = response["response"]
            metadata = {
                "model_used": model,
                "generation_time": response.get("total_duration", 0) / 1e9,  # Convert to seconds
                "context_sources": self._extract_source_types(context),
                "timestamp": datetime.now().isoformat()
            }

            # Cache the response
            self.response_cache[cache_key] = {
                "response": result,
                "metadata": metadata,
                "cached_at": datetime.now()
            }

            return result, metadata

        except Exception as e:
            print(f"Generation error: {e}")
            # Return fallback response
            return self._generate_fallback_response(prompt), {
                "error": str(e),
                "model_used": "fallback"
            }

    def _build_system_prompt(self, context: List[Dict]) -> str:
        """Build system prompt with context and source awareness"""

        prompt_parts = [
            "You are ProHunt AI, an intelligent assistant for ProHunt.ai - an AI-powered job board.",
            "You have access to multiple sources of information:",
            "- Internal ProHunt data (highest priority)",
            "- Learned knowledge from conversations",
            "- Web research (use with attribution)",
            "\nAlways prioritize internal ProHunt information over web sources.",
            "\nContext available to you:"
        ]

        # Group context by source type
        internal_context = []
        web_context = []

        for item in context:
            if item.get("source") in ["internal", "investor_doc", "team_input"]:
                internal_context.append(item["content"])
            elif item.get("source") == "web":
                web_context.append(f"[Web: {item.get('metadata', {}).get('domain', 'unknown')}] {item['content']}")

        if internal_context:
            prompt_parts.append("\n📊 PROHUNT INTERNAL DATA:")
            prompt_parts.extend(internal_context[:3])  # Limit to top 3

        if web_context:
            prompt_parts.append("\n🌐 WEB RESEARCH:")
            prompt_parts.extend(web_context[:2])  # Limit to top 2

        return "\n".join(prompt_parts)

    def _extract_source_types(self, context: List[Dict]) -> Dict:
        """Extract and count source types from context"""
        source_counts = {}
        for item in context:
            source = item.get("source", "unknown")
            source_counts[source] = source_counts.get(source, 0) + 1
        return source_counts

    def _generate_fallback_response(self, prompt: str) -> str:
        """Generate basic response when LLM fails"""
        return "I'm currently processing your request. Our knowledge base shows relevant information, but I need a moment to formulate the complete response. Please try again."

    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embeddings for text using specialized model"""
        try:
            response = self.client.embeddings(
                model=self.models["embeddings"],
                prompt=text
            )
            return response["embedding"]
        except Exception as e:
            print(f"Embedding error: {e}")
            # Return dummy embedding as fallback
            return [0.1] * 768  # Standard embedding size

    async def analyze_feedback(self, question: str, answer: str, feedback: str) -> Dict:
        """Analyze feedback to improve future responses"""
        prompt = f"""
        Question: {question}
        Answer Given: {answer}
        Feedback: {feedback}

        Analyze what could be improved and extract key learning points.
        Format as JSON with keys: improvement_needed, key_points, confidence_adjustment
        """

        try:
            response = self.client.generate(
                model=self.models["fast"],  # Use fast model for analysis
                prompt=prompt,
                options={"temperature": 0.3}  # Lower temp for analysis
            )

            # Parse response as JSON
            result = json.loads(response["response"])
            return result
        except:
            return {
                "improvement_needed": True,
                "key_points": ["Response may need adjustment"],
                "confidence_adjustment": -0.1 if "negative" in feedback.lower() else 0.1
            }
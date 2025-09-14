from typing import List, Dict
import json
from datetime import datetime

class ResponseFormatter:
    """Formats AI responses with clear source attribution"""

    @staticmethod
    def format_response(main_response: str, sources: List[Dict]) -> Dict:
        """
        Format response with clear source differentiation
        Returns formatted response with visual indicators
        """

        # Group sources by type
        internal_sources = [s for s in sources if s["source"] in ["internal", "investor_doc", "team_input"]]
        learned_sources = [s for s in sources if s["source"] == "learned"]
        web_sources = [s for s in sources if s["source"] == "web"]

        formatted = {
            "timestamp": datetime.now().isoformat(),
            "main_response": main_response,
            "sources_used": {
                "internal": len(internal_sources),
                "learned": len(learned_sources),
                "web": len(web_sources)
            },
            "formatted_text": "",
            "source_blocks": []
        }

        # Build formatted response with visual markers
        response_parts = []

        # Main response with primary source indicator
        if internal_sources:
            response_parts.append(f"📊 **[ProHunt Knowledge]**\n{main_response}")
        elif learned_sources:
            response_parts.append(f"🧠 **[AI Learned]**\n{main_response}")
        else:
            response_parts.append(f"🌐 **[Web Research]**\n{main_response}")

        # Add source blocks if multiple source types
        if len(set(s["source"] for s in sources)) > 1:
            response_parts.append("\n---\n**Sources:**")

            if internal_sources:
                response_parts.append("\n📊 **Internal Knowledge:**")
                for source in internal_sources[:2]:
                    snippet = source["content"][:150] + "..."
                    response_parts.append(f"  • {snippet}")

            if web_sources:
                response_parts.append("\n🌐 **Web Research:**")
                for source in web_sources[:2]:
                    url = source.get("metadata", {}).get("url", "Web source")
                    snippet = source["content"][:150] + "..."
                    response_parts.append(f"  • [{url}] {snippet}")

        formatted["formatted_text"] = "\n".join(response_parts)

        # Store detailed source blocks for UI
        for source in sources:
            formatted["source_blocks"].append({
                "type": source["source"],
                "tag": source["tag"],
                "confidence": source["confidence"],
                "content": source["content"],
                "metadata": source.get("metadata", {})
            })

        return formatted

    @staticmethod
    def format_comparison(internal_answer: str, web_answer: str) -> str:
        """Format when there's conflicting information"""
        return f"""
📊 **ProHunt Perspective:**
{internal_answer}

🌐 **Market Research:**
{web_answer}

💡 **Note:** Our internal data might differ from public information as it reflects our specific metrics and strategy.
"""
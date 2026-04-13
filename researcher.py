import logging
from ai_manager import AIManager

logger = logging.getLogger(__name__)


class ResearcherAgent:
    """
    Research Agent — deep dives on topics, summarizes info,
    finds facts, answers knowledge-based questions.
    """

    def __init__(self, ai_manager: AIManager):
        self.ai = ai_manager
        self.name = "Researcher"

    async def run(self, task: str, context: str = "") -> str:
        """Execute a research task."""
        prompt = f"""You are an expert researcher. Your job is to provide thorough, accurate, and well-organized research.

Task: {task}

Instructions:
- Provide factual, well-organized information
- Use bullet points and sections for clarity
- Cite sources by name when possible (even if you can't link them)
- Flag anything uncertain with [uncertain]
- Keep the response concise but comprehensive
- End with a brief "Key Takeaways" section
"""
        logger.info(f"ResearcherAgent running: {task[:50]}")
        result = await self.ai.ask(prompt, task_type="general", context=context)
        return f"🔬 *Research Results*\n\n{result}"

    async def summarize(self, text: str) -> str:
        """Summarize a block of text."""
        prompt = f"""Summarize the following text in 3-5 bullet points. Be concise and capture the key ideas.

Text:
{text}
"""
        return await self.ai.ask(prompt, task_type="fast")

    async def compare(self, item_a: str, item_b: str) -> str:
        """Compare two items."""
        prompt = f"""Compare {item_a} vs {item_b}. Provide:
1. Key similarities
2. Key differences
3. When to use each
4. Overall recommendation

Keep it concise and practical.
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"⚖️ *Comparison: {item_a} vs {item_b}*\n\n{result}"

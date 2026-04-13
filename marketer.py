import logging
from ai_manager import AIManager

logger = logging.getLogger(__name__)


class MarketerAgent:
    """
    Marketer Agent — writes copy, creates marketing strategies,
    social media content, ad campaigns, and growth plans.
    """

    def __init__(self, ai_manager: AIManager):
        self.ai = ai_manager
        self.name = "Marketer"

    async def run(self, task: str, context: str = "") -> str:
        """Execute a marketing task."""
        prompt = f"""You are an expert digital marketer and copywriter.

Marketing Task: {task}

Provide:
1. Strategy overview
2. Target audience definition
3. Key messages (3-5 bullet points)
4. Recommended channels
5. Content ideas (5 specific examples)
6. Success metrics to track

Be practical and actionable.
"""
        logger.info(f"MarketerAgent running: {task[:50]}")
        result = await self.ai.ask(prompt, task_type="general", context=context)
        return f"📣 *Marketing Strategy*\n\n{result}"

    async def write_ad_copy(self, product: str, platform: str = "general") -> str:
        """Write ad copy for a product."""
        prompt = f"""Write compelling ad copy for: {product}
Platform: {platform}

Provide:
- Headline (max 10 words)
- Subheadline (max 20 words)
- Body copy (50-100 words)
- Call to Action (max 5 words)
- 3 alternative headlines

Make it punchy, benefit-focused, and conversion-optimized.
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"📝 *Ad Copy for {product}*\n\n{result}"

    async def social_media_plan(self, brand: str, platforms: list = None) -> str:
        """Create a social media content plan."""
        platforms_str = ", ".join(platforms) if platforms else "Instagram, Twitter, TikTok, LinkedIn"
        prompt = f"""Create a 1-week social media content plan for: {brand}
Platforms: {platforms_str}

For each day (Mon-Sun), provide:
- Platform
- Content type (Reel, Post, Story, Thread)
- Content idea (2-3 sentences)
- Best posting time
- Hashtag suggestions (5)
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"📅 *7-Day Social Media Plan for {brand}*\n\n{result}"

    async def write_email(self, purpose: str, audience: str = "subscribers") -> str:
        """Write a marketing email."""
        prompt = f"""Write a marketing email for: {purpose}
Target audience: {audience}

Structure:
- Subject line (A/B test 2 options)
- Preview text
- Opening hook
- Main body (3-4 paragraphs)
- CTA
- P.S. line

Make it engaging and personal. Use conversational tone.
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"📧 *Marketing Email*\n\n{result}"

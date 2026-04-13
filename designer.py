import logging
from ai_manager import AIManager

logger = logging.getLogger(__name__)


class DesignerAgent:
    """
    Designer Agent — creates design concepts, color palettes, UI descriptions,
    branding ideas, and visual direction.
    """

    def __init__(self, ai_manager: AIManager):
        self.ai = ai_manager
        self.name = "Designer"

    async def run(self, task: str, context: str = "") -> str:
        """Execute a design task."""
        prompt = f"""You are an expert UI/UX and graphic designer. Create detailed, practical design guidance.

Design Task: {task}

Provide:
1. 🎨 Color Palette (hex codes with names)
2. 📐 Layout/Structure description
3. 🔤 Typography recommendations (font pairings)
4. 🖼️ Visual elements and imagery direction
5. 💡 Key design principles to follow
6. 📱 Mobile considerations

Be specific and actionable. Use bullet points.
"""
        logger.info(f"DesignerAgent running: {task[:50]}")
        result = await self.ai.ask(prompt, task_type="general", context=context)
        return f"🎨 *Design Concept*\n\n{result}"

    async def create_color_palette(self, theme: str) -> str:
        """Generate a color palette for a given theme."""
        prompt = f"""Create a professional color palette for: {theme}

Provide exactly 5 colors with:
- Hex code
- Name
- Usage purpose (primary, secondary, accent, background, text)

Format each as: #HEXCODE — Name — Usage
"""
        result = await self.ai.ask(prompt, task_type="fast")
        return f"🎨 *Color Palette for {theme}*\n\n{result}"

    async def name_brand(self, description: str) -> str:
        """Generate brand name ideas."""
        prompt = f"""Generate 10 creative brand name ideas for: {description}

For each name provide:
- The name
- Why it works
- Domain availability suggestion (e.g., name.com likely available/taken)

Make them memorable, unique, and relevant.
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"💡 *Brand Name Ideas*\n\n{result}"

    async def design_shirt(self, concept: str) -> str:
        """Design a shirt concept."""
        prompt = f"""Create a detailed shirt design concept for: {concept}

Include:
1. Front design description
2. Back design description (if any)
3. Color scheme
4. Typography/text elements
5. Print method recommendation (screen print, DTG, embroidery)
6. Target audience
7. Styling suggestions
"""
        result = await self.ai.ask(prompt, task_type="general")
        return f"👕 *Shirt Design Concept*\n\n{result}"

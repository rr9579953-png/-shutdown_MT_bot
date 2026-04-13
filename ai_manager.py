import os
import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)


class AIManager:
    """Routes requests to the best available free AI API."""

    def __init__(self):
        self.gemini_key = os.getenv("GEMINI_API_KEY")
        self.groq_key = os.getenv("GROQ_API_KEY")
        self.deepseek_key = os.getenv("DEEPSEEK_API_KEY")
        self.openrouter_key = os.getenv("OPENROUTER_API_KEY")

    async def ask(self, prompt: str, task_type: str = "general", context: str = "") -> str:
        """
        Route request to best AI based on task type.
        - code → DeepSeek
        - fast / short → Groq
        - general / design → Gemini
        - fallback → OpenRouter
        """
        full_prompt = f"{context}\n\n{prompt}".strip() if context else prompt

        if task_type == "code":
            result = await self._try_deepseek(full_prompt)
            if result:
                return result

        if task_type in ("fast", "quick"):
            result = await self._try_groq(full_prompt)
            if result:
                return result

        result = await self._try_gemini(full_prompt)
        if result:
            return result

        result = await self._try_groq(full_prompt)
        if result:
            return result

        result = await self._try_deepseek(full_prompt)
        if result:
            return result

        result = await self._try_openrouter(full_prompt)
        if result:
            return result

        return "All AI APIs are currently unavailable. Please try again later."

    async def _try_gemini(self, prompt: str) -> Optional[str]:
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.gemini_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None, lambda: model.generate_content(prompt)
            )
            return response.text
        except Exception as e:
            logger.warning(f"Gemini failed: {e}")
            return None

    async def _try_groq(self, prompt: str) -> Optional[str]:
        try:
            from groq import Groq
            client = Groq(api_key=self.groq_key)
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    messages=[{"role": "user", "content": prompt}],
                    model="llama3-8b-8192",
                )
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"Groq failed: {e}")
            return None

    async def _try_deepseek(self, prompt: str) -> Optional[str]:
        try:
            from openai import OpenAI
            client = OpenAI(
                api_key=self.deepseek_key,
                base_url="https://api.deepseek.com"
            )
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    model="deepseek-chat",
                    messages=[{"role": "user", "content": prompt}],
                )
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"DeepSeek failed: {e}")
            return None

    async def _try_openrouter(self, prompt: str) -> Optional[str]:
        try:
            if not self.openrouter_key:
                return None
            from openai import OpenAI
            client = OpenAI(
                api_key=self.openrouter_key,
                base_url="https://openrouter.ai/api/v1"
            )
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: client.chat.completions.create(
                    model="mistralai/mistral-7b-instruct:free",
                    messages=[{"role": "user", "content": prompt}],
                )
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.warning(f"OpenRouter failed: {e}")
            return None

    async def generate_code(self, feature_description: str) -> str:
        """Generate Python code for a new feature."""
        prompt = f"""You are an expert Python developer. Write complete, production-ready Python code for the following feature.
Return ONLY the code with no explanation or markdown.

Feature: {feature_description}

Requirements:
- Use async/await where appropriate
- Include proper error handling
- Follow PEP8 style
- Add docstrings
"""
        return await self.ask(prompt, task_type="code")

import logging
from ai_manager import AIManager
from services.sheets_service import SheetsService

logger = logging.getLogger(__name__)


class DataEntryAgent:
    """
    Data Entry Agent — processes, organizes, and logs data.
    Handles structured data input, tracking, and formatting.
    """

    def __init__(self, ai_manager: AIManager, sheets_service: SheetsService = None):
        self.ai = ai_manager
        self.sheets = sheets_service or SheetsService()
        self.name = "DataEntry"

    async def run(self, task: str, context: str = "") -> str:
        """Execute a data entry or processing task."""
        prompt = f"""You are an expert data analyst and organizer.

Data Task: {task}

Provide:
1. Structured data output (use tables or lists)
2. Data validation notes
3. Suggested storage format (JSON, CSV, etc.)
4. Any data quality issues found
5. Next steps for using this data

Be precise and organized.
"""
        logger.info(f"DataEntryAgent running: {task[:50]}")
        result = await self.ai.ask(prompt, task_type="general", context=context)
        return f"📊 *Data Entry Report*\n\n{result}"

    async def log_income(self, amount: float, category: str, note: str = "") -> str:
        """Log an income transaction to Google Sheets."""
        success = await self.sheets.add_transaction("income", category, amount, note)
        if success:
            return f"✅ Income logged: ${amount:.2f} — {category}" + (f" ({note})" if note else "")
        return "❌ Failed to log income. Google Sheets may not be configured."

    async def log_expense(self, amount: float, category: str, note: str = "") -> str:
        """Log an expense transaction to Google Sheets."""
        success = await self.sheets.add_transaction("expense", category, amount, note)
        if success:
            return f"✅ Expense logged: ${amount:.2f} — {category}" + (f" ({note})" if note else "")
        return "❌ Failed to log expense. Google Sheets may not be configured."

    async def get_financial_summary(self) -> str:
        """Get financial summary from Google Sheets."""
        return await self.sheets.get_summary()

    async def parse_and_structure(self, raw_text: str) -> str:
        """Parse raw text into structured data."""
        prompt = f"""Parse and structure the following raw text into clean, organized data.
Output as JSON if the data is structured, or as a formatted table if tabular.

Raw text:
{raw_text}
"""
        result = await self.ai.ask(prompt, task_type="fast")
        return f"📋 *Structured Data*\n\n{result}"

    async def extract_fields(self, text: str, fields: list) -> str:
        """Extract specific fields from text."""
        fields_str = ", ".join(fields)
        prompt = f"""Extract the following fields from the text: {fields_str}

Text: {text}

Format output as:
Field: Value
(one per line)

If a field is not found, write: Field: [not found]
"""
        return await self.ai.ask(prompt, task_type="fast")

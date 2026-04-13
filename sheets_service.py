import os
import json
import logging
import asyncio
from typing import List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class SheetsService:
    """
    Google Sheets integration for income/expense tracking.
    Requires GOOGLE_SHEETS_CREDENTIALS_JSON and GOOGLE_SHEET_ID env vars.
    """

    def __init__(self):
        self.sheet_id = os.getenv("GOOGLE_SHEET_ID")
        self.credentials_json = os.getenv("GOOGLE_SHEETS_CREDENTIALS_JSON")
        self._client = None
        self._sheet = None

    def _get_client(self):
        if self._client is None:
            import gspread
            from google.oauth2.service_account import Credentials

            scopes = [
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive"
            ]

            if self.credentials_json:
                if self.credentials_json.strip().startswith("{"):
                    creds_data = json.loads(self.credentials_json)
                else:
                    with open(self.credentials_json) as f:
                        creds_data = json.load(f)

                creds = Credentials.from_service_account_info(creds_data, scopes=scopes)
            else:
                raise ValueError("GOOGLE_SHEETS_CREDENTIALS_JSON not set")

            self._client = gspread.authorize(creds)
        return self._client

    def _get_sheet(self, worksheet_name: str = "Transactions"):
        gc = self._get_client()
        spreadsheet = gc.open_by_key(self.sheet_id)
        try:
            return spreadsheet.worksheet(worksheet_name)
        except Exception:
            sheet = spreadsheet.add_worksheet(
                title=worksheet_name, rows=1000, cols=10
            )
            sheet.append_row(["Date", "Type", "Category", "Amount", "Note"])
            return sheet

    async def add_transaction(
        self,
        transaction_type: str,
        category: str,
        amount: float,
        note: str = ""
    ) -> bool:
        """Add an income or expense transaction."""
        if not self.sheet_id or not self.credentials_json:
            logger.warning("Google Sheets not configured")
            return False

        try:
            loop = asyncio.get_event_loop()
            await loop.run_in_executor(
                None,
                lambda: self._get_sheet().append_row([
                    datetime.utcnow().strftime("%Y-%m-%d %H:%M"),
                    transaction_type,
                    category,
                    amount,
                    note
                ])
            )
            return True
        except Exception as e:
            logger.error(f"Sheets add_transaction error: {e}")
            return False

    async def get_summary(self) -> str:
        """Get income/expense summary."""
        if not self.sheet_id or not self.credentials_json:
            return "Google Sheets not configured."

        try:
            loop = asyncio.get_event_loop()
            records = await loop.run_in_executor(
                None,
                lambda: self._get_sheet().get_all_records()
            )
            income = sum(float(r["Amount"]) for r in records if r["Type"] == "income")
            expense = sum(float(r["Amount"]) for r in records if r["Type"] == "expense")
            balance = income - expense

            return (
                f"📊 *Financial Summary*\n"
                f"💰 Income: ${income:,.2f}\n"
                f"💸 Expenses: ${expense:,.2f}\n"
                f"💵 Balance: ${balance:,.2f}\n"
                f"📝 Total entries: {len(records)}"
            )
        except Exception as e:
            logger.error(f"Sheets get_summary error: {e}")
            return f"Could not fetch summary: {e}"

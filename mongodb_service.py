import os
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

_client = None
_db = None


def get_db():
    global _client, _db
    if _db is None:
        from pymongo import MongoClient
        uri = os.getenv("MONGODB_URI")
        if not uri:
            raise ValueError("MONGODB_URI not set")
        _client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        _db = _client["r10bot"]
        logger.info("MongoDB connected")
    return _db


class MongoService:
    """Handles all MongoDB operations: memories, task history, user context."""

    def __init__(self):
        self.db = None

    def _ensure_connected(self):
        if self.db is None:
            self.db = get_db()

    def save_memory(self, user_id: str, key: str, value: Any) -> bool:
        """Save a memory for a user."""
        try:
            self._ensure_connected()
            self.db.memories.update_one(
                {"user_id": user_id, "key": key},
                {"$set": {"value": value, "updated_at": datetime.utcnow()}},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"save_memory error: {e}")
            return False

    def get_memory(self, user_id: str, key: str) -> Optional[Any]:
        """Get a memory for a user."""
        try:
            self._ensure_connected()
            doc = self.db.memories.find_one({"user_id": user_id, "key": key})
            return doc["value"] if doc else None
        except Exception as e:
            logger.error(f"get_memory error: {e}")
            return None

    def get_all_memories(self, user_id: str) -> Dict:
        """Get all memories for a user."""
        try:
            self._ensure_connected()
            docs = self.db.memories.find({"user_id": user_id})
            return {d["key"]: d["value"] for d in docs}
        except Exception as e:
            logger.error(f"get_all_memories error: {e}")
            return {}

    def log_task(self, user_id: str, task: str, result: str, agent: str = "ai_manager") -> bool:
        """Log a completed task to history."""
        try:
            self._ensure_connected()
            self.db.task_history.insert_one({
                "user_id": user_id,
                "task": task,
                "result": result[:2000],
                "agent": agent,
                "timestamp": datetime.utcnow()
            })
            return True
        except Exception as e:
            logger.error(f"log_task error: {e}")
            return False

    def get_task_history(self, user_id: str, limit: int = 10) -> List[Dict]:
        """Get recent task history for a user."""
        try:
            self._ensure_connected()
            docs = self.db.task_history.find(
                {"user_id": user_id},
                sort=[("timestamp", -1)],
                limit=limit
            )
            return list(docs)
        except Exception as e:
            logger.error(f"get_task_history error: {e}")
            return []

    def save_user_context(self, user_id: str, context: Dict) -> bool:
        """Save or update a user's context."""
        try:
            self._ensure_connected()
            context["updated_at"] = datetime.utcnow()
            self.db.user_context.update_one(
                {"user_id": user_id},
                {"$set": context},
                upsert=True
            )
            return True
        except Exception as e:
            logger.error(f"save_user_context error: {e}")
            return False

    def get_user_context(self, user_id: str) -> Dict:
        """Get a user's context."""
        try:
            self._ensure_connected()
            doc = self.db.user_context.find_one({"user_id": user_id})
            if doc:
                doc.pop("_id", None)
            return doc or {}
        except Exception as e:
            logger.error(f"get_user_context error: {e}")
            return {}

    def ping(self) -> bool:
        """Check if MongoDB is reachable."""
        try:
            self._ensure_connected()
            self.db.command("ping")
            return True
        except Exception:
            return False

import asyncio
import logging
import os
from datetime import datetime
from smart_router import SmartRouter

logger = logging.getLogger(__name__)

PING_INTERVAL_SECONDS = 14 * 60  # 14 minutes


class Officer:
    """
    Runs every 14 minutes to ping all deployments and keep them awake.
    Also sends status reports to the admin Telegram user.
    """

    def __init__(self, bot=None, admin_chat_id: str = None):
        self.router = SmartRouter()
        self.bot = bot
        self.admin_chat_id = admin_chat_id or os.getenv("ADMIN_CHAT_ID")
        self.running = False
        self.ping_count = 0

    async def start(self):
        """Start the officer loop."""
        self.running = True
        logger.info("Officer started — pinging every 14 minutes")
        while self.running:
            await self._run_cycle()
            await asyncio.sleep(PING_INTERVAL_SECONDS)

    async def stop(self):
        """Stop the officer loop."""
        self.running = False
        logger.info("Officer stopped")

    async def _run_cycle(self):
        """Execute one ping cycle."""
        self.ping_count += 1
        logger.info(f"Officer cycle #{self.ping_count} at {datetime.utcnow().isoformat()}")

        try:
            results = await self.router.keep_alive()
            up_count = sum(1 for v in results.values() if v == "up")
            total = len(results)

            if self.ping_count % 10 == 0 and self.bot and self.admin_chat_id:
                report = self.router.get_status_report()
                try:
                    await self.bot.send_message(
                        chat_id=self.admin_chat_id,
                        text=f"🛡️ Officer Report #{self.ping_count}\n\n{report}",
                        parse_mode="Markdown"
                    )
                except Exception as e:
                    logger.warning(f"Could not send officer report: {e}")

            logger.info(f"Cycle #{self.ping_count}: {up_count}/{total} platforms up")
        except Exception as e:
            logger.error(f"Officer cycle failed: {e}")

    async def manual_ping(self) -> str:
        """Manually trigger a ping and return the report."""
        await self.router.ping_all()
        return self.router.get_status_report()

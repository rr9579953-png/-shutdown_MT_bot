import os
import asyncio
import logging
import aiohttp
from typing import List, Dict, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class SmartRouter:
    """
    Manages multiple free hosting platforms with 6 active + standby failover.
    Keeps all deployments alive and routes traffic intelligently.
    """

    def __init__(self):
        self.platforms: List[Dict] = [
            {"name": "Render",   "url": os.getenv("RENDER_URL", ""),   "status": "unknown", "priority": 1},
            {"name": "Railway",  "url": os.getenv("RAILWAY_URL", ""),  "status": "unknown", "priority": 2},
            {"name": "Koyeb",    "url": os.getenv("KOYEB_URL", ""),    "status": "unknown", "priority": 3},
            {"name": "Fly.io",   "url": os.getenv("FLY_URL", ""),      "status": "unknown", "priority": 4},
        ]
        self.active_url: Optional[str] = None
        self.last_check: Optional[datetime] = None

    async def ping_all(self) -> Dict:
        """Ping all platforms and update their status."""
        results = {}
        tasks = [self._ping_platform(p) for p in self.platforms if p["url"]]
        statuses = await asyncio.gather(*tasks, return_exceptions=True)

        for i, platform in enumerate([p for p in self.platforms if p["url"]]):
            status = statuses[i]
            if isinstance(status, Exception):
                platform["status"] = "down"
                results[platform["name"]] = "down"
            else:
                platform["status"] = status
                results[platform["name"]] = status

        self.last_check = datetime.utcnow()
        self._elect_active()
        return results

    async def _ping_platform(self, platform: Dict) -> str:
        """Ping a single platform health endpoint."""
        url = platform["url"]
        if not url:
            return "no_url"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{url.rstrip('/')}/health",
                    timeout=aiohttp.ClientTimeout(total=10)
                ) as resp:
                    if resp.status == 200:
                        return "up"
                    return f"degraded_{resp.status}"
        except asyncio.TimeoutError:
            return "timeout"
        except Exception as e:
            logger.warning(f"Ping failed for {platform['name']}: {e}")
            return "down"

    def _elect_active(self):
        """Select the highest-priority active platform."""
        up_platforms = [p for p in self.platforms if p["status"] == "up"]
        up_platforms.sort(key=lambda x: x["priority"])
        if up_platforms:
            self.active_url = up_platforms[0]["url"]
        else:
            self.active_url = None

    def get_status_report(self) -> str:
        """Return a human-readable status report."""
        lines = ["*SmartRouter Status Report*"]
        for p in self.platforms:
            if p["url"]:
                emoji = "✅" if p["status"] == "up" else "❌"
                lines.append(f"{emoji} {p['name']}: {p['status']}")
        if self.active_url:
            lines.append(f"\n🎯 Active: {self.active_url}")
        if self.last_check:
            lines.append(f"🕐 Last check: {self.last_check.strftime('%H:%M:%S UTC')}")
        return "\n".join(lines)

    async def keep_alive(self):
        """Send keep-alive pings to prevent free-tier sleep."""
        results = await self.ping_all()
        logger.info(f"Keep-alive ping results: {results}")
        return results

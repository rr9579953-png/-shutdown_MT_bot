import asyncio
import logging
import os
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)

ALLOWED_COMMANDS = [
    "ls", "pwd", "echo", "cat", "pip", "python", "git",
    "curl", "wget", "df", "du", "ps", "top", "uname",
    "mkdir", "touch", "cp", "mv", "rm", "chmod"
]

MAX_OUTPUT_LENGTH = 3000


class TermuxHands:
    """
    Execute shell commands on Android (Termux) or server from Telegram.
    Commands are whitelisted for safety.
    """

    def __init__(self, authorized_users: list = None):
        self.authorized_users = authorized_users or []
        admin_id = os.getenv("ADMIN_CHAT_ID")
        if admin_id:
            self.authorized_users.append(str(admin_id))

    def is_authorized(self, user_id: str) -> bool:
        return str(user_id) in self.authorized_users

    def is_safe_command(self, command: str) -> bool:
        """Check if the command starts with an allowed prefix."""
        cmd_base = command.strip().split()[0] if command.strip() else ""
        return cmd_base in ALLOWED_COMMANDS

    async def execute(self, command: str, user_id: str) -> str:
        """
        Execute a shell command and return the output.
        Only authorized users can run commands.
        """
        if not self.is_authorized(user_id):
            return "❌ You are not authorized to run shell commands."

        if not self.is_safe_command(command):
            cmd_base = command.strip().split()[0] if command.strip() else "(empty)"
            return (
                f"❌ Command `{cmd_base}` is not in the allowed list.\n"
                f"Allowed: {', '.join(ALLOWED_COMMANDS)}"
            )

        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    command,
                    shell=True,
                    capture_output=True,
                    text=True,
                    timeout=30
                )
            )
            output = result.stdout + result.stderr
            if not output:
                output = "(no output)"
            if len(output) > MAX_OUTPUT_LENGTH:
                output = output[:MAX_OUTPUT_LENGTH] + "\n... (truncated)"
            return f"```\n$ {command}\n{output}\n```"
        except subprocess.TimeoutExpired:
            return "❌ Command timed out (30s limit)."
        except Exception as e:
            logger.error(f"TermuxHands error: {e}")
            return f"❌ Error executing command: {e}"

    async def install_package(self, package: str, user_id: str) -> str:
        """Install a Python package via pip."""
        return await self.execute(f"pip install {package}", user_id)

    async def git_pull(self, user_id: str) -> str:
        """Pull latest code from git."""
        return await self.execute("git pull origin main", user_id)

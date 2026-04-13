import os
import logging
import base64
from typing import Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class GithubChef:
    """
    Self-update capability: generate code and push to GitHub automatically.
    Used when the user sends /update [feature] via Telegram.
    """

    def __init__(self):
        self.pat = os.getenv("GITHUB_PAT")
        self.repo_name = os.getenv("GITHUB_REPO", "")

    def _get_github(self):
        from github import Github
        return Github(self.pat)

    def _get_repo(self):
        g = self._get_github()
        return g.get_repo(self.repo_name)

    async def push_new_feature(
        self,
        feature_name: str,
        code: str,
        commit_message: str = None
    ) -> str:
        """
        Push a new Python file to the GitHub repo.
        Returns a status message.
        """
        if not self.pat or not self.repo_name:
            return "❌ GitHub PAT or repo name not configured. Set GITHUB_PAT and GITHUB_REPO."

        import asyncio
        loop = asyncio.get_event_loop()

        def _push():
            repo = self._get_repo()
            filename = f"features/{feature_name.lower().replace(' ', '_')}.py"
            msg = commit_message or f"feat: add {feature_name} [{datetime.utcnow().strftime('%Y-%m-%d %H:%M')}]"
            file_content = code.encode("utf-8")

            try:
                existing = repo.get_contents(filename)
                repo.update_file(
                    path=filename,
                    message=msg,
                    content=file_content,
                    sha=existing.sha
                )
                return f"✅ Updated `{filename}` on GitHub\n📝 Commit: {msg}"
            except Exception:
                repo.create_file(
                    path=filename,
                    message=msg,
                    content=file_content
                )
                return f"✅ Created `{filename}` on GitHub\n📝 Commit: {msg}"

        try:
            result = await loop.run_in_executor(None, _push)
            return result
        except Exception as e:
            logger.error(f"GitHub push failed: {e}")
            return f"❌ Failed to push to GitHub: {e}"

    async def update_existing_file(self, filepath: str, code: str, commit_message: str) -> str:
        """Update an existing file in the repo."""
        if not self.pat or not self.repo_name:
            return "❌ GitHub not configured."

        import asyncio
        loop = asyncio.get_event_loop()

        def _update():
            repo = self._get_repo()
            try:
                existing = repo.get_contents(filepath)
                repo.update_file(
                    path=filepath,
                    message=commit_message,
                    content=code.encode("utf-8"),
                    sha=existing.sha
                )
                return f"✅ Updated `{filepath}` on GitHub"
            except Exception as e:
                return f"❌ Update failed: {e}"

        return await loop.run_in_executor(None, _update)

    async def get_repo_info(self) -> str:
        """Get basic info about the connected repo."""
        if not self.pat or not self.repo_name:
            return "❌ GitHub not configured."

        import asyncio
        loop = asyncio.get_event_loop()

        def _info():
            repo = self._get_repo()
            return (
                f"📦 Repo: {repo.full_name}\n"
                f"⭐ Stars: {repo.stargazers_count}\n"
                f"🌿 Branch: {repo.default_branch}\n"
                f"📅 Updated: {repo.updated_at.strftime('%Y-%m-%d')}"
            )

        try:
            return await loop.run_in_executor(None, _info)
        except Exception as e:
            return f"❌ Could not fetch repo info: {e}"

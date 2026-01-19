import asyncio
import subprocess
from pathlib import Path
from typing import Optional

from openai import AsyncOpenAI

from utils.config import config
from utils.logger import logger
from models.llm import GenerateChangelogResponse


class LLMService:
    """Service for LLM-powered changelog generation."""

    def __init__(self):
        self._client = None

    def _get_client(self):
        """Get or create OpenAI client."""
        if self._client is None and config.OPENAI_API_KEY:
            self._client = AsyncOpenAI(
                api_key=config.OPENAI_API_KEY,
                base_url=config.OPENAI_BASE_URL
            )
        return self._client

    @property
    def client(self):
        """Get client (lazy initialization)."""
        return self._get_client()

    async def generate_changelog(
        self,
        apk_path: str,
        version_name: str,
        previous_version: Optional[str] = None
    ) -> GenerateChangelogResponse:
        """
        Generate changelog using LLM based on git diff.

        Args:
            apk_path: Path to APK file
            version_name: Current version name
            previous_version: Previous version name (optional)

        Returns:
            GenerateChangelogResponse with generated changelog
        """
        try:
            # Check if LLM is configured
            if not config.OPENAI_API_KEY:
                return GenerateChangelogResponse(
                    success=False,
                    error={
                        "code": "LLM_NOT_CONFIGURED",
                        "message": "LLM API is not configured",
                        "details": "Set OPENAI_API_KEY in .env file or settings"
                    }
                )

            # Get git diff
            git_diff = await self._get_git_diff(apk_path, previous_version)

            # Generate changelog
            logger.info("Generating changelog with LLM...")

            prompt = self._build_prompt(git_diff, version_name, previous_version)

            response = await self.client.chat.completions.create(
                model=config.OPENAI_MODEL,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that generates clear, structured changelogs for mobile app releases."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=1000
            )

            changelog = response.choices[0].message.content
            tokens_used = response.usage.total_tokens

            logger.info(f"Changelog generated successfully ({tokens_used} tokens)")

            return GenerateChangelogResponse(
                success=True,
                changelog=changelog,
                gitDiff=git_diff,
                modelUsed=config.OPENAI_MODEL,
                tokensUsed=tokens_used
            )

        except Exception as e:
            logger.error(f"Error generating changelog: {str(e)}", exc_info=True)
            return GenerateChangelogResponse(
                success=False,
                error={
                    "code": "LLM_API_ERROR",
                    "message": "Failed to generate changelog",
                    "details": str(e),
                    "suggestion": "Check your LLM API configuration and try again"
                }
            )

    async def _get_git_diff(
        self,
        apk_path: str,
        previous_version: Optional[str] = None
    ) -> str:
        """
        Get git diff for the project.

        Args:
            apk_path: Path to APK file
            previous_version: Previous version to diff from

        Returns:
            Git diff string
        """
        try:
            # Find git repository
            apk_file = Path(apk_path)
            repo_path = self._find_git_repo(apk_file)

            if not repo_path:
                logger.warning("No git repository found near APK file")
                return ""

            # Get git diff
            if previous_version:
                # Diff from previous tag
                tag = f"v{previous_version}"
                cmd = ["git", "-C", str(repo_path), "diff", tag, "HEAD"]
            else:
                # Diff from last commit
                cmd = ["git", "-C", str(repo_path), "diff", "HEAD~1", "HEAD"]

            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await process.communicate()

            if process.returncode == 0:
                diff = stdout.decode("utf-8", errors="ignore")
                logger.info(f"Git diff retrieved: {len(diff)} bytes")
                return diff[:10000]  # Limit to 10k characters
            else:
                logger.warning(f"Git diff failed: {stderr.decode()}")
                return ""

        except Exception as e:
            logger.warning(f"Error getting git diff: {str(e)}")
            return ""

    def _find_git_repo(self, path: Path) -> Optional[Path]:
        """
        Find git repository by searching upwards from path.

        Args:
            path: Starting path

        Returns:
            Path to git repository or None
        """
        current = path.parent if path.is_file() else path

        while current != current.parent:  # Not at root
            git_dir = current / ".git"
            if git_dir.exists():
                return current
            current = current.parent

        return None

    def _build_prompt(
        self,
        git_diff: str,
        version_name: str,
        previous_version: Optional[str]
    ) -> str:
        """Build prompt for LLM."""
        prompt = f"""Generate a changelog for version {version_name}."""

        if previous_version:
            prompt += f" Previous version was {previous_version}."

        if git_diff:
            prompt += f"""

Here are the git changes since the last release:

```
{git_diff[:5000]}
```

"""
        else:
            prompt += "\n\nNo git diff available."

        prompt += """
Please generate a structured changelog in the following format:

### New Features
- Feature 1
- Feature 2

### Bug Fixes
- Bug fix 1
- Bug fix 2

### Improvements
- Improvement 1
- Improvement 2

Keep it concise and user-friendly. Focus on changes that affect end users.
"""
        return prompt

    async def test_connection(self) -> dict:
        """Test connection to LLM API."""
        if not config.OPENAI_API_KEY:
            return {
                "success": False,
                "message": "LLM API is not configured"
            }

        try:
            response = await self.client.chat.completions.create(
                model=config.OPENAI_MODEL,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10
            )

            logger.info("LLM API connection successful")
            return {
                "success": True,
                "details": {
                    "model": config.OPENAI_MODEL,
                    "provider": "openai"
                }
            }

        except Exception as e:
            logger.error(f"LLM API connection test failed: {str(e)}")
            return {
                "success": False,
                "message": "Connection failed",
                "details": str(e)
            }


llm_service = LLMService()

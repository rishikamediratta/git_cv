import logging
import os
import asyncio
import base64
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv

from app.models.github import GitHubRepository

logger = logging.getLogger(__name__)

# Load backend/.env regardless of the directory used to launch Uvicorn.
load_dotenv(Path(__file__).resolve().parents[2] / ".env")

GITHUB_API_URL = "https://api.github.com"
REQUEST_TIMEOUT_SECONDS = 10.0
ENRICHMENT_CONCURRENCY = 8
README_EXCERPT_LENGTH = 2_000


class GitHubServiceError(Exception):
    """A safe, frontend-ready error from the GitHub API integration."""

    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


class GitHubService:
    """Fetch and normalize public repository metadata from GitHub."""

    def __init__(self, token: str | None = None) -> None:
        self._token = token if token is not None else os.getenv("GITHUB_TOKEN")

    async def fetch_public_repositories(self, username: str) -> list[GitHubRepository]:
        try:
            async with httpx.AsyncClient(
                base_url=GITHUB_API_URL,
                headers=self._headers(),
                timeout=REQUEST_TIMEOUT_SECONDS,
            ) as client:
                response = await client.get(
                    f"/users/{username}/repos",
                    params={"page": 1, "per_page": 100, "sort": "updated"},
                )
        except httpx.RequestError:
            logger.exception("Unable to reach GitHub while loading repositories for %s", username)
            raise GitHubServiceError(
                status_code=503,
                detail="Unable to reach GitHub right now. Please try again.",
            ) from None

        self._raise_for_error(response, username)

        try:
            repositories = response.json()
        except (OSError, OverflowError, ValueError):
            logger.error("GitHub returned a non-JSON repository response for %s", username)
            raise GitHubServiceError(
                status_code=502,
                detail="GitHub returned an unexpected response. Please try again.",
            ) from None

        if not isinstance(repositories, list):
            logger.error("GitHub returned an invalid repository payload for %s", username)
            raise GitHubServiceError(
                status_code=502,
                detail="GitHub returned an unexpected response. Please try again.",
            )

        public_repositories = [
            repository
            for repository in repositories
            if isinstance(repository, dict) and not repository.get("private", False)
        ]

        async with httpx.AsyncClient(
            base_url=GITHUB_API_URL,
            headers=self._headers(),
            timeout=REQUEST_TIMEOUT_SECONDS,
        ) as client:
            semaphore = asyncio.Semaphore(ENRICHMENT_CONCURRENCY)
            enriched = await asyncio.gather(
                *(self._enrich_repository(client, repository, semaphore) for repository in public_repositories)
            )
        return enriched

    async def _enrich_repository(
        self, client: httpx.AsyncClient, repository: dict[str, Any], semaphore: asyncio.Semaphore
    ) -> GitHubRepository:
        name = repository.get("name")
        owner_data = repository.get("owner")
        owner = owner_data.get("login") if isinstance(owner_data, dict) else ""
        if not isinstance(name, str) or not isinstance(owner, str) or not name or not owner:
            return self._to_repository(repository)

        async with semaphore:
            readme_response, languages_response = await asyncio.gather(
                client.get(f"/repos/{owner}/{name}/readme"),
                client.get(f"/repos/{owner}/{name}/languages"),
                return_exceptions=True,
            )
        readme = self._readme_excerpt(readme_response)
        languages = self._languages(languages_response)
        return self._to_repository(repository, readme_excerpt=readme, languages=languages)

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "GitCV/0.1.0",
            "X-GitHub-Api-Version": "2022-11-28",
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    @staticmethod
    def _raise_for_error(response: httpx.Response, username: str) -> None:
        if response.status_code == 404:
            raise GitHubServiceError(
                status_code=404,
                detail=f"GitHub user '{username}' was not found.",
            )

        rate_limit_remaining = response.headers.get("X-RateLimit-Remaining")
        if response.status_code == 429 or (
            response.status_code == 403 and rate_limit_remaining == "0"
        ):
            reset_at = GitHubService._rate_limit_reset_time(response.headers.get("X-RateLimit-Reset"))
            retry_message = f" Try again after {reset_at}." if reset_at else " Try again later."
            raise GitHubServiceError(
                status_code=429,
                detail=(
                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN for a higher limit."
                    f"{retry_message}"
                ),
            )

        if response.is_error:
            logger.error(
                "GitHub returned status %s while loading repositories for %s",
                response.status_code,
                username,
            )
            raise GitHubServiceError(
                status_code=502,
                detail="GitHub could not load repositories right now. Please try again.",
            )

    @staticmethod
    def _rate_limit_reset_time(value: str | None) -> str | None:
        if value is None:
            return None

        try:
            return datetime.fromtimestamp(int(value), tz=timezone.utc).isoformat()
        except ValueError:
            return None

    @staticmethod
    def _to_repository(
        repository: dict[str, Any], readme_excerpt: str = "", languages: dict[str, int] | None = None
    ) -> GitHubRepository:
        language = repository.get("language")
        normalized_language = language if isinstance(language, str) else None
        description = repository.get("description")
        tags = GitHubService._strings(repository.get("topics", []))
        tech = GitHubService._unique_strings([normalized_language, *tags])

        return GitHubRepository(
            name=str(repository.get("name", "")),
            description=description if isinstance(description, str) else "",
            language=normalized_language,
            tags=tags,
            tech=tech,
            stars=GitHubService._non_negative_int(repository.get("stargazers_count")),
            forks=GitHubService._non_negative_int(repository.get("forks_count")),
            url=repository.get("html_url") if isinstance(repository.get("html_url"), str) else "",
            readme_excerpt=readme_excerpt,
            languages=languages or {},
            topics=tags,
            is_owner=not bool(repository.get("fork")),
            owner=(repository.get("owner") or {}).get("login", "") if isinstance(repository.get("owner"), dict) else "",
        )

    @staticmethod
    def _readme_excerpt(response: object) -> str:
        if isinstance(response, Exception) or not isinstance(response, httpx.Response) or response.status_code != 200:
            return ""
        try:
            encoded = response.json().get("content", "")
            if not isinstance(encoded, str):
                return ""
            decoded = base64.b64decode(encoded, validate=False).decode("utf-8", errors="replace")
            return " ".join(decoded.split())[:README_EXCERPT_LENGTH]
        except (ValueError, UnicodeError, AttributeError):
            return ""

    @staticmethod
    def _languages(response: object) -> dict[str, int]:
        if isinstance(response, Exception) or not isinstance(response, httpx.Response) or response.status_code != 200:
            return {}
        try:
            payload = response.json()
        except ValueError:
            return {}
        if not isinstance(payload, dict):
            return {}
        return {name: value for name, value in payload.items() if isinstance(name, str) and isinstance(value, int) and value >= 0}

    @staticmethod
    def _strings(values: object) -> list[str]:
        if not isinstance(values, Iterable) or isinstance(values, (str, bytes)):
            return []
        return [value for value in values if isinstance(value, str) and value]

    @staticmethod
    def _unique_strings(values: Iterable[str | None]) -> list[str]:
        return list(dict.fromkeys(value for value in values if value))

    @staticmethod
    def _non_negative_int(value: object) -> int:
        return value if isinstance(value, int) and value >= 0 else 0

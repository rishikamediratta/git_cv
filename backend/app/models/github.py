"""GitHub data models for GitCV V1.

Extends the V0 ``GitHubRepository`` with enriched fields: README excerpts,
full language breakdowns, repository URLs, and ownership information.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class GitHubRepository(BaseModel):
    """Repository metadata returned to the GitCV frontend.

    V0 fields (``name``, ``description``, ``language``, ``tags``, ``tech``,
    ``stars``, ``forks``) are preserved for backward compatibility.  V1 adds
    ``url``, ``readme_excerpt``, ``languages``, ``topics``, and ``is_owner``.
    """

    name: str
    description: str
    language: str | None = None
    tags: list[str] = Field(default_factory=list)
    tech: list[str] = Field(default_factory=list)
    stars: int = 0
    forks: int = 0

    # V1 enrichment fields
    url: str = ""
    readme_excerpt: str = ""
    languages: dict[str, int] = Field(
        default_factory=dict,
        description="Language name → byte count from the GitHub Languages API.",
    )
    topics: list[str] = Field(default_factory=list)
    is_owner: bool = True
    owner: str = ""

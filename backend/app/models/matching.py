"""Project matching models for GitCV V1."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.github import GitHubRepository
from app.models.jd import JDAnalysisResult


class MatchRequest(BaseModel):
    """Payload for the project matching endpoint."""

    repositories: list[GitHubRepository]
    jd_analysis: JDAnalysisResult


class SkillEvidence(BaseModel):
    """Evidence linking a single skill to a repository."""

    skill: str
    evidence_ids: list[str] = Field(default_factory=list)
    reasoning: str = ""


class ProjectMatch(BaseModel):
    """Matching result for a single repository against the JD."""

    repo_name: str
    repo_url: str = ""
    relevance_score: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Individual relevance to the JD (0–1).",
    )
    matched_skills: list[SkillEvidence] = Field(default_factory=list)
    evidence_summary: str = ""
    evidence_details: list[str] = Field(default_factory=list)


class MatchResult(BaseModel):
    """Full matching output returned by the matching endpoint."""

    ranked_projects: list[ProjectMatch] = Field(default_factory=list)
    jd_coverage: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Fraction of JD requirements covered across all repos.",
    )
    covered_skills: list[str] = Field(default_factory=list)
    uncovered_skills: list[str] = Field(default_factory=list)

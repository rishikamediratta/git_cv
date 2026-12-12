"""Job Description analysis models for GitCV V1."""

from __future__ import annotations

from pydantic import BaseModel, Field


class JDAnalysisRequest(BaseModel):
    """Payload sent by the frontend to request JD analysis."""

    job_description: str = Field(
        ...,
        min_length=20,
        max_length=20_000,
        description="Raw job description text pasted by the user.",
    )


class JDAnalysisResult(BaseModel):
    """Structured extraction of a Job Description."""

    target_role: str = ""
    required_skills: list[str] = Field(default_factory=list)
    preferred_skills: list[str] = Field(default_factory=list)
    responsibilities: list[str] = Field(default_factory=list)
    key_requirements: list[str] = Field(default_factory=list)
    experience_level: str = ""
    raw_text: str = Field(
        default="",
        description="Original JD text, retained so downstream services can reference it.",
    )

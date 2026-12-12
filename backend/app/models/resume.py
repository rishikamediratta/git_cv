"""Resume generation and evaluation models for GitCV V1."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.models.jd import JDAnalysisResult
from app.models.matching import ProjectMatch


# ---------------------------------------------------------------------------
# User profile (optional fields supplied by the user)
# ---------------------------------------------------------------------------

class ExperienceEntry(BaseModel):
    title: str = ""
    company: str = ""
    period: str = ""
    bullets: list[str] = Field(default_factory=list)


class EducationEntry(BaseModel):
    degree: str = ""
    institution: str = ""
    year: str = ""


class UserProfile(BaseModel):
    """Information the user provides about themselves."""

    name: str = ""
    email: str = ""
    phone: str = ""
    location: str = ""
    github_url: str = ""
    linkedin_url: str = ""
    website_url: str = ""
    summary: str = ""
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    additional_skills: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Resume generation
# ---------------------------------------------------------------------------

class ResumeRequest(BaseModel):
    """Payload for the resume generation endpoint."""

    selected_projects: list[ProjectMatch] = Field(default_factory=list)
    jd_analysis: JDAnalysisResult
    profile: UserProfile


class ProjectBullet(BaseModel):
    """A single resume bullet with evidence traceability."""

    text: str
    evidence_ids: list[str] = Field(
        default_factory=list,
        description="Evidence IDs supporting this bullet. Empty means user-provided.",
    )
    is_user_provided: bool = False


class ProjectSection(BaseModel):
    """A project entry in the generated resume."""

    name: str
    url: str = ""
    technologies: list[str] = Field(default_factory=list)
    bullets: list[ProjectBullet] = Field(default_factory=list)


class GeneratedResume(BaseModel):
    """The full AI-generated resume."""

    target_role: str = ""
    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    projects: list[ProjectSection] = Field(default_factory=list)
    experience: list[ExperienceEntry] = Field(default_factory=list)
    education: list[EducationEntry] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Resume evaluation
# ---------------------------------------------------------------------------

class EvaluationRequest(BaseModel):
    """Payload for the resume evaluation endpoint."""

    resume: GeneratedResume
    jd_analysis: JDAnalysisResult
    evidence_ids: list[str] = Field(
        default_factory=list,
        description="All valid evidence IDs from the enrichment phase.",
    )


class SkillAssessment(BaseModel):
    """Assessment status for a single skill from the JD."""

    skill: str
    status: str = Field(
        default="not_demonstrated",
        description=(
            "One of: demonstrated, user_provided, not_demonstrated, "
            "claimed_but_unsupported"
        ),
    )
    evidence_ids: list[str] = Field(default_factory=list)
    notes: str = ""


class EvaluationResult(BaseModel):
    """Resume evaluation output."""

    match_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Weighted skill-coverage score (0–100).",
    )
    scoring_breakdown: str = ""
    demonstrated_skills: list[SkillAssessment] = Field(default_factory=list)
    user_provided_skills: list[SkillAssessment] = Field(default_factory=list)
    missing_skills: list[SkillAssessment] = Field(default_factory=list)
    unsupported_claims: list[SkillAssessment] = Field(default_factory=list)
    jd_coverage: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
        description="Percentage of JD requirements addressed.",
    )
    improvement_suggestions: list[str] = Field(default_factory=list)

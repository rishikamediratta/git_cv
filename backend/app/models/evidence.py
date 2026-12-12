"""Structured evidence models used across GitCV V1 services.

Every generated resume claim must be traceable to one of these evidence
records or to information explicitly supplied by the user.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class EvidenceSourceType(str, Enum):
    """Where a piece of evidence was extracted from."""

    REPO_METADATA = "repo_metadata"
    README = "readme"
    LANGUAGE = "language"
    TOPIC = "topic"
    USER_PROVIDED = "user_provided"


class EvidenceRecord(BaseModel):
    """A single traceable piece of evidence.

    ``evidence_id`` is a stable string such as
    ``repo:my-app:readme:excerpt-0`` that resume bullets reference.
    """

    evidence_id: str
    repository: str | None = None
    source_type: EvidenceSourceType
    source_url: str | None = None
    content: str = Field(
        default="",
        description="Extracted text or value. Treated as untrusted data.",
    )


class EvidenceCatalog(BaseModel):
    """A collection of evidence records gathered for a user's profile."""

    records: list[EvidenceRecord] = Field(default_factory=list)

    def lookup(self, evidence_id: str) -> EvidenceRecord | None:
        """Find an evidence record by ID."""
        for record in self.records:
            if record.evidence_id == evidence_id:
                return record
        return None

    def ids(self) -> set[str]:
        return {r.evidence_id for r in self.records}

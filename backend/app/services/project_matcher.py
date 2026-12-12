"""Explainable repository ranking based on evidence supplied by GitHub."""

from __future__ import annotations

import re

from app.models.github import GitHubRepository
from app.models.jd import JDAnalysisResult
from app.models.matching import MatchResult, ProjectMatch, SkillEvidence


class ProjectMatcherService:
    """Scores required skills at 0.7 and preferred skills at 0.3, deterministically."""

    def match(self, repositories: list[GitHubRepository], jd: JDAnalysisResult) -> MatchResult:
        required = self._unique(jd.required_skills)
        preferred = self._unique(jd.preferred_skills)
        requirements = [(skill, 0.7 / len(required) if required else 0.0) for skill in required]
        requirements += [(skill, 0.3 / len(preferred) if preferred else 0.0) for skill in preferred]
        if not requirements:
            requirements = [(skill, 1 / len(self._unique(jd.key_requirements))) for skill in self._unique(jd.key_requirements)] or []

        ranked: list[ProjectMatch] = []
        all_covered: set[str] = set()
        for repo in repositories:
            matched: list[SkillEvidence] = []
            score = 0.0
            for skill, weight in requirements:
                evidence = self._evidence_for(repo, skill)
                if evidence:
                    matched.append(SkillEvidence(skill=skill, evidence_ids=evidence, reasoning=self._reasoning(evidence)))
                    score += weight
                    all_covered.add(skill)
            details = [f"{item.skill}: {item.reasoning}" for item in matched]
            ranked.append(ProjectMatch(
                repo_name=repo.name,
                repo_url=repo.url,
                relevance_score=round(min(score, 1.0), 3),
                matched_skills=matched,
                evidence_summary=("Matches " + ", ".join(item.skill for item in matched)) if matched else "No JD requirements found in available repository evidence.",
                evidence_details=details,
            ))
        ranked.sort(key=lambda item: (-item.relevance_score, item.repo_name.lower()))
        all_skills = self._unique([*required, *preferred])
        return MatchResult(
            ranked_projects=ranked,
            jd_coverage=round(len(all_covered) / len(all_skills), 3) if all_skills else 0.0,
            covered_skills=sorted(all_covered, key=str.lower),
            uncovered_skills=[skill for skill in all_skills if skill not in all_covered],
        )

    @staticmethod
    def _unique(values: list[str]) -> list[str]:
        return list(dict.fromkeys(value.strip() for value in values if value.strip()))

    @staticmethod
    def _evidence_for(repo: GitHubRepository, skill: str) -> list[str]:
        tokens = [part for part in re.split(r"[^a-z0-9+#.]+", skill.lower()) if len(part) > 1]
        if not tokens:
            return []
        fields = {f"repo:{repo.name}:language:{name}": name for name in repo.languages}
        fields.update({f"repo:{repo.name}:topic:{name}": name for name in repo.topics})
        fields[f"repo:{repo.name}:metadata"] = " ".join(filter(None, [repo.name, repo.description, repo.language, *repo.tech]))
        fields[f"repo:{repo.name}:readme"] = repo.readme_excerpt
        return [evidence_id for evidence_id, text in fields.items() if any(token in text.lower() for token in tokens)]

    @staticmethod
    def _reasoning(ids: list[str]) -> str:
        sources = sorted({item.split(":")[2] for item in ids if len(item.split(":")) > 2})
        return "Found in " + ", ".join(sources) + " evidence."

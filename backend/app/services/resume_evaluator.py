"""Deterministic resume coverage evaluation with evidence validation."""

from __future__ import annotations

from app.models.jd import JDAnalysisResult
from app.models.resume import EvaluationRequest, EvaluationResult, SkillAssessment


class ResumeEvaluatorService:
    def evaluate(self, request: EvaluationRequest) -> EvaluationResult:
        resume_text = " ".join([
            request.resume.summary, *request.resume.skills,
            *(bullet.text for project in request.resume.projects for bullet in project.bullets),
        ]).lower()
        valid_ids = set(request.evidence_ids)
        used_ids = {eid for project in request.resume.projects for bullet in project.bullets for eid in bullet.evidence_ids}
        unsupported = [
            SkillAssessment(skill=bullet.text, status="claimed_but_unsupported", evidence_ids=bullet.evidence_ids, notes="This resume claim has no valid GitHub evidence reference.")
            for project in request.resume.projects for bullet in project.bullets
            if not bullet.is_user_provided and (not bullet.evidence_ids or not set(bullet.evidence_ids).issubset(valid_ids))
        ]
        def assessments(skills: list[str]) -> tuple[list[SkillAssessment], list[SkillAssessment]]:
            shown: list[SkillAssessment] = []
            missing: list[SkillAssessment] = []
            for skill in dict.fromkeys(item.strip() for item in skills if item.strip()):
                if skill.lower() in resume_text:
                    shown.append(SkillAssessment(skill=skill, status="demonstrated", evidence_ids=sorted(used_ids & valid_ids), notes="Mentioned in the generated resume."))
                else:
                    missing.append(SkillAssessment(skill=skill, status="not_demonstrated", notes="Not demonstrated in available evidence."))
            return shown, missing
        required_shown, required_missing = assessments(request.jd_analysis.required_skills)
        preferred_shown, preferred_missing = assessments(request.jd_analysis.preferred_skills)
        required_ratio = len(required_shown) / (len(required_shown) + len(required_missing)) if (required_shown or required_missing) else 0
        preferred_ratio = len(preferred_shown) / (len(preferred_shown) + len(preferred_missing)) if (preferred_shown or preferred_missing) else 0
        score = (required_ratio * 0.7 + preferred_ratio * 0.3) * 100
        all_shown = [*required_shown, *preferred_shown]
        all_missing = [*required_missing, *preferred_missing]
        total = len(all_shown) + len(all_missing)
        return EvaluationResult(
            match_score=round(score, 1),
            scoring_breakdown="70% required-skill coverage + 30% preferred-skill coverage.",
            demonstrated_skills=all_shown,
            missing_skills=all_missing,
            unsupported_claims=unsupported,
            jd_coverage=round((len(all_shown) / total * 100) if total else 0, 1),
            improvement_suggestions=[f"Add verifiable evidence for {item.skill}." for item in all_missing[:3]],
        )

"""Generate evidence-grounded resume content with Gemini."""

from __future__ import annotations

from app.models.resume import GeneratedResume, ResumeRequest
from app.services.gemini_client import generate_json


class ResumeGeneratorService:
    def generate(self, request: ResumeRequest) -> GeneratedResume:
        evidence = [
            {"name": project.repo_name, "url": project.repo_url, "matched_skills": [item.model_dump() for item in project.matched_skills], "details": project.evidence_details}
            for project in request.selected_projects
        ]
        payload = generate_json(
            "Write a concise, ATS-readable resume as JSON only. Use exactly keys target_role, summary, skills, projects, experience, education, certifications. "
            "Each project must have name, url, technologies and bullets; every bullet has text, evidence_ids, is_user_provided. "
            "Never make a project claim unless its evidence_ids come from the supplied evidence IDs. Use profile details only as user-provided claims.\n\n"
            f"JD: {request.jd_analysis.model_dump()}\nPROFILE: {request.profile.model_dump()}\nPROJECT EVIDENCE: {evidence}"
        )
        resume = GeneratedResume(**payload)
        valid_ids = {eid for project in request.selected_projects for skill in project.matched_skills for eid in skill.evidence_ids}
        for project in resume.projects:
            for bullet in project.bullets:
                bullet.evidence_ids = [eid for eid in bullet.evidence_ids if eid in valid_ids]
                if not bullet.evidence_ids and not bullet.is_user_provided:
                    bullet.is_user_provided = True
        return resume

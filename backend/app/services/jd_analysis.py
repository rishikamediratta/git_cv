"""Gemini-backed extraction of structured job-description requirements."""

from __future__ import annotations

from app.models.jd import JDAnalysisResult
from app.services.gemini_client import generate_json


class JDAnalysisService:
    def analyze(self, job_description: str) -> JDAnalysisResult:
        result = generate_json(
            "Extract a job description into JSON only. Do not invent skills or facts. "
            "Use exactly these keys: target_role (string), required_skills (array of concise strings), "
            "preferred_skills (array), responsibilities (array), key_requirements (array), experience_level (string).\n\n"
            f"JOB DESCRIPTION:\n{job_description}"
        )
        return JDAnalysisResult(**result, raw_text=job_description)

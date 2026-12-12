from __future__ import annotations

from io import BytesIO

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

from app.models.resume import EvaluationRequest, EvaluationResult, GeneratedResume, ResumeRequest
from app.services.gemini_client import GeminiServiceError
from app.services.resume_evaluator import ResumeEvaluatorService
from app.services.resume_generator import ResumeGeneratorService

router = APIRouter(prefix="/api/resume", tags=["resume"])


@router.post("/generate", response_model=GeneratedResume)
async def generate_resume(request: ResumeRequest) -> GeneratedResume:
    try:
        return ResumeGeneratorService().generate(request)
    except GeminiServiceError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/evaluate", response_model=EvaluationResult)
async def evaluate_resume(request: EvaluationRequest) -> EvaluationResult:
    return ResumeEvaluatorService().evaluate(request)


@router.post("/export-pdf")
async def export_pdf(resume: GeneratedResume) -> StreamingResponse:
    output = BytesIO()
    document = SimpleDocTemplate(output, pagesize=letter, title="GitCV Resume")
    styles = getSampleStyleSheet()
    story = [Paragraph(resume.target_role or "Resume", styles["Title"])]
    if resume.summary:
        story += [Spacer(1, 10), Paragraph(resume.summary, styles["BodyText"])]
    if resume.skills:
        story += [Spacer(1, 10), Paragraph("Skills", styles["Heading2"]), Paragraph(", ".join(resume.skills), styles["BodyText"])]
    if resume.projects:
        story += [Spacer(1, 10), Paragraph("Projects", styles["Heading2"])]
        for project in resume.projects:
            story.append(Paragraph(project.name, styles["Heading3"]))
            for bullet in project.bullets:
                story.append(Paragraph(f"• {bullet.text}", styles["BodyText"]))
    document.build(story)
    output.seek(0)
    return StreamingResponse(output, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=gitcv-resume.pdf"})

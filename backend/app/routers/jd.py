from fastapi import APIRouter, HTTPException

from app.models.jd import JDAnalysisRequest, JDAnalysisResult
from app.services.gemini_client import GeminiServiceError
from app.services.jd_analysis import JDAnalysisService

router = APIRouter(prefix="/api/jd", tags=["job description"])


@router.post("/analyze", response_model=JDAnalysisResult)
async def analyze_job_description(request: JDAnalysisRequest) -> JDAnalysisResult:
    try:
        return JDAnalysisService().analyze(request.job_description)
    except GeminiServiceError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

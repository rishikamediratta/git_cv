from fastapi import APIRouter

from app.models.matching import MatchRequest, MatchResult
from app.services.project_matcher import ProjectMatcherService

router = APIRouter(prefix="/api", tags=["matching"])


@router.post("/match", response_model=MatchResult)
async def match_projects(request: MatchRequest) -> MatchResult:
    return ProjectMatcherService().match(request.repositories, request.jd_analysis)

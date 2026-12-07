"""Resume upload and structured extraction API routes."""

from fastapi import APIRouter, Depends, File, UploadFile

from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.resume import ResumeExtractionResponse
from app.services.resume_service import process_resume_upload

router = APIRouter(prefix="/resumes", tags=["Resumes"])


@router.post("/extract", response_model=ResumeExtractionResponse)
async def extract_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
) -> ResumeExtractionResponse:
    """Extract structured resume data from PDF or DOCX for user review (does not auto-save)."""
    return await process_resume_upload(file)

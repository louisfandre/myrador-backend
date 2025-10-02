"""
Analysis schemas.
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.analysis import AnalysisType, AnalysisStatus


class AnalysisBase(BaseModel):
    """Base analysis schema."""
    title: str
    analysis_type: AnalysisType
    content: Optional[str] = None
    summary: Optional[str] = None
    key_insights: Optional[List[Dict[str, Any]]] = None
    recommendations: Optional[List[Dict[str, Any]]] = None
    confidence_score: Optional[str] = None


class AnalysisCreate(AnalysisBase):
    """Analysis creation schema."""
    folder_id: int
    source_document_id: Optional[int] = None


class Analysis(AnalysisBase):
    """Analysis response schema."""
    id: int
    folder_id: int
    status: AnalysisStatus
    source_document_id: Optional[int] = None
    openai_assistant_id: Optional[str] = None
    openai_thread_id: Optional[str] = None
    openai_run_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class AnalysisResponse(Analysis):
    """Analysis response schema with additional info."""
    folder_name: Optional[str] = None
    source_document_name: Optional[str] = None

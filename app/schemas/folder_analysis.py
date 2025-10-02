from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class FolderAnalysisBase(BaseModel):
    analysis_type: str
    title: str
    content: str
    context: Optional[str] = None

class FolderAnalysisCreate(FolderAnalysisBase):
    pass

class FolderAnalysisUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    context: Optional[str] = None

class FolderAnalysisResponse(FolderAnalysisBase):
    id: int
    folder_id: int
    documents_analyzed: int
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

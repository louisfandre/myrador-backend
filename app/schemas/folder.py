"""
Folder schemas.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.folder import FolderStatus


class FolderBase(BaseModel):
    """Base folder schema."""
    name: str
    description: Optional[str] = None
    status: FolderStatus = FolderStatus.ACTIVE
    company_name: Optional[str] = None
    company_website: Optional[str] = None
    company_linkedin: Optional[str] = None
    company_description: Optional[str] = None
    deal_stage: Optional[str] = None
    target_investment: Optional[str] = None
    sector: Optional[str] = None
    geography: Optional[str] = None


class FolderCreate(FolderBase):
    """Folder creation schema."""
    fund_id: int


class FolderUpdate(BaseModel):
    """Folder update schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[FolderStatus] = None
    company_name: Optional[str] = None
    company_website: Optional[str] = None
    company_linkedin: Optional[str] = None
    company_description: Optional[str] = None
    deal_stage: Optional[str] = None
    target_investment: Optional[str] = None
    sector: Optional[str] = None
    geography: Optional[str] = None


class Folder(FolderBase):
    """Folder response schema."""
    id: int
    fund_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FolderResponse(Folder):
    """Folder response schema with additional info."""
    document_count: Optional[int] = 0
    analysis_count: Optional[int] = 0
    fund_name: Optional[str] = None

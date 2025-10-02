"""
Organization schemas.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class OrganizationBase(BaseModel):
    """Base organization schema."""
    name: str
    subdomain: str
    description: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None


class OrganizationCreate(OrganizationBase):
    """Organization creation schema."""
    pass


class OrganizationUpdate(BaseModel):
    """Organization update schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    website: Optional[str] = None
    logo_url: Optional[str] = None
    custom_domain: Optional[str] = None


class Organization(OrganizationBase):
    """Organization response schema."""
    id: int
    is_active: bool
    custom_domain: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class OrganizationResponse(Organization):
    """Organization response schema with additional info."""
    user_count: Optional[int] = 0
    fund_count: Optional[int] = 0

"""
Company metadata schemas.
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from decimal import Decimal


class CompanyMetadataBase(BaseModel):
    """Base company metadata schema."""
    company_name: str
    legal_name: Optional[str] = None
    website: Optional[str] = None
    linkedin_url: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None
    sub_sector: Optional[str] = None
    founded_year: Optional[int] = None
    employee_count: Optional[str] = None
    revenue_range: Optional[str] = None
    headquarters: Optional[str] = None
    countries_operating: Optional[List[str]] = None
    last_funding_round: Optional[str] = None
    total_funding: Optional[Decimal] = None
    valuation: Optional[Decimal] = None
    currency: str = "EUR"
    ceo_name: Optional[str] = None
    ceo_linkedin: Optional[str] = None
    cto_name: Optional[str] = None
    cto_linkedin: Optional[str] = None
    founders: Optional[List[Dict[str, Any]]] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    business_model: Optional[str] = None
    key_metrics: Optional[Dict[str, Any]] = None
    competitors: Optional[List[str]] = None
    investors: Optional[List[Dict[str, Any]]] = None


class CompanyMetadataCreate(CompanyMetadataBase):
    """Company metadata creation schema."""
    folder_id: int


class CompanyMetadataUpdate(BaseModel):
    """Company metadata update schema."""
    company_name: Optional[str] = None
    legal_name: Optional[str] = None
    website: Optional[str] = None
    linkedin_url: Optional[str] = None
    industry: Optional[str] = None
    sector: Optional[str] = None
    sub_sector: Optional[str] = None
    founded_year: Optional[int] = None
    employee_count: Optional[str] = None
    revenue_range: Optional[str] = None
    headquarters: Optional[str] = None
    countries_operating: Optional[List[str]] = None
    last_funding_round: Optional[str] = None
    total_funding: Optional[Decimal] = None
    valuation: Optional[Decimal] = None
    currency: Optional[str] = None
    ceo_name: Optional[str] = None
    ceo_linkedin: Optional[str] = None
    cto_name: Optional[str] = None
    cto_linkedin: Optional[str] = None
    founders: Optional[List[Dict[str, Any]]] = None
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    description: Optional[str] = None
    business_model: Optional[str] = None
    key_metrics: Optional[Dict[str, Any]] = None
    competitors: Optional[List[str]] = None
    investors: Optional[List[Dict[str, Any]]] = None


class CompanyMetadata(CompanyMetadataBase):
    """Company metadata response schema."""
    id: int
    folder_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class CompanyMetadataResponse(CompanyMetadata):
    """Company metadata response schema with additional info."""
    folder_name: Optional[str] = None

"""
Fund schemas.
"""
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from decimal import Decimal


class FundBase(BaseModel):
    """Base fund schema."""
    name: str
    description: Optional[str] = None
    fund_type: Optional[str] = None
    target_size: Optional[Decimal] = None
    currency: str = "EUR"
    vintage_year: Optional[int] = None


class FundCreateRequest(FundBase):
    """Fund creation request schema (without organization_id)."""
    pass


class FundCreate(FundBase):
    """Fund creation schema."""
    organization_id: int


class FundUpdate(BaseModel):
    """Fund update schema."""
    name: Optional[str] = None
    description: Optional[str] = None
    fund_type: Optional[str] = None
    target_size: Optional[Decimal] = None
    currency: Optional[str] = None
    vintage_year: Optional[int] = None


class Fund(FundBase):
    """Fund response schema."""
    id: int
    organization_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class FundResponse(Fund):
    """Fund response schema with additional info."""
    folder_count: Optional[int] = 0

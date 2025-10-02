"""
Fund management endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.fund import Fund, FundCreate, FundCreateRequest, FundUpdate, FundResponse
from app.models.fund import Fund as FundModel
from app.utils.dependencies import get_current_user, get_current_organization
from app.models.user import User
from app.models.organization import Organization

router = APIRouter(prefix="/funds", tags=["funds"])


@router.post("/", response_model=FundResponse)
async def create_fund(
    fund_data: FundCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Create a new fund for current organization.
    """
    # Create fund
    db_fund = FundModel(
        name=fund_data.name,
        description=fund_data.description,
        fund_type=fund_data.fund_type,
        target_size=fund_data.target_size,
        currency=fund_data.currency,
        vintage_year=fund_data.vintage_year,
        organization_id=current_organization.id
    )
    db.add(db_fund)
    db.commit()
    db.refresh(db_fund)
    
    return FundResponse(
        id=db_fund.id,
        name=db_fund.name,
        description=db_fund.description,
        fund_type=db_fund.fund_type,
        target_size=db_fund.target_size,
        currency=db_fund.currency,
        vintage_year=db_fund.vintage_year,
        organization_id=db_fund.organization_id,
        created_at=db_fund.created_at,
        updated_at=db_fund.updated_at,
        folder_count=0
    )


@router.get("/{fund_id}", response_model=FundResponse)
async def get_fund(
    fund_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Get a specific fund by ID.
    """
    fund = db.query(FundModel).filter(
        FundModel.id == fund_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not fund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fund not found"
        )
    
    return FundResponse(
        id=fund.id,
        name=fund.name,
        description=fund.description,
        fund_type=fund.fund_type,
        target_size=fund.target_size,
        currency=fund.currency,
        vintage_year=fund.vintage_year,
        organization_id=fund.organization_id,
        created_at=fund.created_at,
        updated_at=fund.updated_at,
        folder_count=len(fund.folders)
    )


@router.get("/", response_model=List[FundResponse])
async def list_funds(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    List all funds for current organization.
    """
    funds = db.query(FundModel).filter(
        FundModel.organization_id == current_organization.id
    ).offset(skip).limit(limit).all()
    
    return [
        FundResponse(
            id=fund.id,
            name=fund.name,
            description=fund.description,
            fund_type=fund.fund_type,
            target_size=fund.target_size,
            currency=fund.currency,
            vintage_year=fund.vintage_year,
            organization_id=fund.organization_id,
            created_at=fund.created_at,
            updated_at=fund.updated_at,
            folder_count=len(fund.folders)
        )
        for fund in funds
    ]


@router.put("/{fund_id}", response_model=FundResponse)
async def update_fund(
    fund_id: int,
    fund_data: FundUpdate,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Update a specific fund.
    """
    fund = db.query(FundModel).filter(
        FundModel.id == fund_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not fund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fund not found"
        )
    
    # Update fund fields
    for field, value in fund_data.dict(exclude_unset=True).items():
        setattr(fund, field, value)
    
    db.commit()
    db.refresh(fund)
    
    return FundResponse(
        id=fund.id,
        name=fund.name,
        description=fund.description,
        fund_type=fund.fund_type,
        target_size=fund.target_size,
        currency=fund.currency,
        vintage_year=fund.vintage_year,
        organization_id=fund.organization_id,
        created_at=fund.created_at,
        updated_at=fund.updated_at,
        folder_count=len(fund.folders)
    )


@router.delete("/{fund_id}")
async def delete_fund(
    fund_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Delete a specific fund.
    """
    fund = db.query(FundModel).filter(
        FundModel.id == fund_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not fund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fund not found"
        )
    
    # Check if fund has folders
    if fund.folders:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete fund with existing folders"
        )
    
    db.delete(fund)
    db.commit()
    
    return {"message": "Fund deleted successfully"}

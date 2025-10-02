"""
Organization management endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.schemas.organization import Organization, OrganizationCreate, OrganizationUpdate, OrganizationResponse
from app.models.organization import Organization as OrganizationModel
from app.utils.dependencies import get_current_user, get_current_organization
from app.models.user import User

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("/", response_model=List[OrganizationResponse])
async def list_organizations(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all organizations (admin only).
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    organizations = db.query(OrganizationModel).offset(skip).limit(limit).all()
    return [
        OrganizationResponse(
            id=org.id,
            name=org.name,
            subdomain=org.subdomain,
            description=org.description,
            website=org.website,
            logo_url=org.logo_url,
            is_active=org.is_active,
            custom_domain=org.custom_domain,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=len(org.users),
            fund_count=len(org.funds)
        )
        for org in organizations
    ]


@router.post("/", response_model=OrganizationResponse)
async def create_organization(
    organization_data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new organization (admin only).
    """
    if not current_user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enough permissions"
        )
    
    # Check if subdomain already exists
    existing_org = db.query(OrganizationModel).filter(
        OrganizationModel.subdomain == organization_data.subdomain
    ).first()
    
    if existing_org:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subdomain already exists"
        )
    
    # Create organization
    db_organization = OrganizationModel(**organization_data.model_dump())
    db.add(db_organization)
    db.commit()
    db.refresh(db_organization)
    
    return OrganizationResponse(
        id=db_organization.id,
        name=db_organization.name,
        subdomain=db_organization.subdomain,
        description=db_organization.description,
        website=db_organization.website,
        logo_url=db_organization.logo_url,
        is_active=db_organization.is_active,
        custom_domain=db_organization.custom_domain,
        created_at=db_organization.created_at,
        updated_at=db_organization.updated_at,
        user_count=0,
        fund_count=0
    )


@router.get("/me", response_model=OrganizationResponse)
async def get_my_organization(
    current_organization: OrganizationModel = Depends(get_current_organization)
):
    """
    Get current user's organization.
    """
    return OrganizationResponse(
        id=current_organization.id,
        name=current_organization.name,
        subdomain=current_organization.subdomain,
        description=current_organization.description,
        website=current_organization.website,
        logo_url=current_organization.logo_url,
        is_active=current_organization.is_active,
        custom_domain=current_organization.custom_domain,
        created_at=current_organization.created_at,
        updated_at=current_organization.updated_at,
        user_count=len(current_organization.users),
        fund_count=len(current_organization.funds)
    )


@router.put("/me", response_model=OrganizationResponse)
async def update_my_organization(
    organization_data: OrganizationUpdate,
    current_organization: OrganizationModel = Depends(get_current_organization),
    db: Session = Depends(get_db)
):
    """
    Update current user's organization.
    """
    # Update organization fields
    for field, value in organization_data.dict(exclude_unset=True).items():
        setattr(current_organization, field, value)
    
    db.commit()
    db.refresh(current_organization)
    
    return OrganizationResponse(
        id=current_organization.id,
        name=current_organization.name,
        subdomain=current_organization.subdomain,
        description=current_organization.description,
        website=current_organization.website,
        logo_url=current_organization.logo_url,
        is_active=current_organization.is_active,
        custom_domain=current_organization.custom_domain,
        created_at=current_organization.created_at,
        updated_at=current_organization.updated_at,
        user_count=len(current_organization.users),
        fund_count=len(current_organization.funds)
    )

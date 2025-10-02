"""
Folder management endpoints.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.schemas.folder import Folder, FolderCreate, FolderUpdate, FolderResponse
from app.models.folder import Folder as FolderModel
from app.models.fund import Fund
from app.utils.dependencies import get_current_user, get_current_organization
from app.models.user import User
from app.models.organization import Organization

router = APIRouter(prefix="/folders", tags=["folders"])


@router.get("/", response_model=List[FolderResponse])
async def list_folders(
    fund_id: Optional[int] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    List all folders for current organization, optionally filtered by fund.
    """
    # Récupérer tous les fonds de l'organisation
    fund_ids = db.query(Fund.id).filter(Fund.organization_id == current_user.organization_id).all()
    fund_ids = [f[0] for f in fund_ids]
    
    # Récupérer les dossiers
    query = db.query(FolderModel).filter(FolderModel.fund_id.in_(fund_ids))
    
    if fund_id:
        query = query.filter(FolderModel.fund_id == fund_id)
    
    folders = query.offset(skip).limit(limit).all()
    
    return [
        FolderResponse(
            id=folder.id,
            name=folder.name,
            description=folder.description,
            status=folder.status,
            company_name=folder.company_name,
            company_website=folder.company_website,
            company_linkedin=folder.company_linkedin,
            company_description=folder.company_description,
            deal_stage=folder.deal_stage,
            target_investment=folder.target_investment,
            sector=folder.sector,
            geography=folder.geography,
            fund_id=folder.fund_id,
            created_at=folder.created_at,
            updated_at=folder.updated_at,
            document_count=0,
            analysis_count=0,
            fund_name="Fonds Test"
        )
        for folder in folders
    ]


@router.post("/", response_model=FolderResponse)
async def create_folder(
    folder_data: FolderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Create a new folder.
    """
    # Verify fund belongs to current organization
    fund = db.query(Fund).filter(
        Fund.id == folder_data.fund_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not fund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Fund not found"
        )
    
    # Create folder
    db_folder = FolderModel(**folder_data.model_dump())
    db.add(db_folder)
    db.commit()
    db.refresh(db_folder)
    
    return FolderResponse(
        id=db_folder.id,
        name=db_folder.name,
        description=db_folder.description,
        status=db_folder.status,
        company_name=db_folder.company_name,
        company_website=db_folder.company_website,
        company_linkedin=db_folder.company_linkedin,
        company_description=db_folder.company_description,
        deal_stage=db_folder.deal_stage,
        target_investment=db_folder.target_investment,
        sector=db_folder.sector,
        geography=db_folder.geography,
        fund_id=db_folder.fund_id,
        created_at=db_folder.created_at,
        updated_at=db_folder.updated_at,
        document_count=0,
        analysis_count=0,
        fund_name=fund.name
    )


@router.get("/{folder_id}", response_model=FolderResponse)
async def get_folder(
    folder_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Get a specific folder by ID.
    """
    folder = db.query(FolderModel).join(Fund).filter(
        FolderModel.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    
    return FolderResponse(
        id=folder.id,
        name=folder.name,
        description=folder.description,
        status=folder.status,
        company_name=folder.company_name,
        company_website=folder.company_website,
        company_linkedin=folder.company_linkedin,
        company_description=folder.company_description,
        deal_stage=folder.deal_stage,
        target_investment=folder.target_investment,
        sector=folder.sector,
        geography=folder.geography,
        fund_id=folder.fund_id,
        created_at=folder.created_at,
        updated_at=folder.updated_at,
        document_count=len(folder.documents),
        analysis_count=len(folder.analyses),
        fund_name=folder.fund.name if folder.fund else None
    )


@router.put("/{folder_id}", response_model=FolderResponse)
async def update_folder(
    folder_id: int,
    folder_data: FolderUpdate,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Update a specific folder.
    """
    folder = db.query(FolderModel).join(Fund).filter(
        FolderModel.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    
    # Update folder fields
    for field, value in folder_data.dict(exclude_unset=True).items():
        setattr(folder, field, value)
    
    db.commit()
    db.refresh(folder)
    
    return FolderResponse(
        id=folder.id,
        name=folder.name,
        description=folder.description,
        status=folder.status,
        company_name=folder.company_name,
        company_website=folder.company_website,
        company_linkedin=folder.company_linkedin,
        company_description=folder.company_description,
        deal_stage=folder.deal_stage,
        target_investment=folder.target_investment,
        sector=folder.sector,
        geography=folder.geography,
        fund_id=folder.fund_id,
        created_at=folder.created_at,
        updated_at=folder.updated_at,
        document_count=len(folder.documents),
        analysis_count=len(folder.analyses),
        fund_name=folder.fund.name if folder.fund else None
    )


@router.delete("/{folder_id}")
async def delete_folder(
    folder_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Delete a specific folder.
    """
    folder = db.query(FolderModel).join(Fund).filter(
        FolderModel.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    
    # Check if folder has documents or analyses
    if folder.documents or folder.analyses or folder.agent_analyses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete folder with existing documents or analyses"
        )
    
    db.delete(folder)
    db.commit()
    
    return {"message": "Folder deleted successfully"}

"""
AI analysis endpoints using OpenAI.
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
from app.core.database import get_db
from app.schemas.analysis import Analysis, AnalysisCreate, AnalysisResponse
from app.models.analysis import Analysis as AnalysisModel, AnalysisType, AnalysisStatus
from app.models.folder import Folder as FolderModel
from app.models.fund import Fund as FundModel
from app.models.document import Document as DocumentModel
from app.services.openai_service import OpenAIService
from app.utils.dependencies import get_current_user, get_current_organization
from app.models.user import User
from app.models.organization import Organization
import asyncio
import json

router = APIRouter(prefix="/analyses", tags=["analyses"])


async def process_analysis_background(
    analysis_id: int,
    document_ids: List[int],
    analysis_type: AnalysisType,
    db: Session
):
    """
    Background task to process AI analysis.
    """
    try:
        # Update analysis status to processing
        analysis = db.query(AnalysisModel).filter(AnalysisModel.id == analysis_id).first()
        if analysis:
            analysis.status = AnalysisStatus.PROCESSING
            db.commit()
        
        # Initialize OpenAI service
        openai_service = OpenAIService()
        
        # Create assistant if needed
        await openai_service.create_assistant()
        
        # Upload documents to OpenAI
        file_ids = []
        for doc_id in document_ids:
            document = db.query(DocumentModel).filter(DocumentModel.id == doc_id).first()
            if document and document.file_type == DocumentType.PDF:
                # For now, we'll simulate file upload
                # In production, you'd download from S3 and upload to OpenAI
                file_ids.append(f"file_{doc_id}")
        
        if not file_ids:
            raise ValueError("No valid documents found for analysis")
        
        # Create analysis thread
        thread_id = await openai_service.create_analysis_thread(file_ids, analysis_type)
        
        # Run analysis
        analysis_result = await openai_service.run_analysis(thread_id, analysis_type)
        
        # Update analysis with results
        analysis = db.query(AnalysisModel).filter(AnalysisModel.id == analysis_id).first()
        if analysis:
            analysis.status = AnalysisStatus.COMPLETED
            analysis.content = analysis_result["content"]
            analysis.summary = analysis_result["summary"]
            analysis.key_insights = analysis_result["key_insights"]
            analysis.recommendations = analysis_result["recommendations"]
            analysis.confidence_score = analysis_result["confidence_score"]
            analysis.openai_thread_id = thread_id
            analysis.completed_at = db.func.now()
            db.commit()
    
    except Exception as e:
        # Update analysis status to failed
        analysis = db.query(AnalysisModel).filter(AnalysisModel.id == analysis_id).first()
        if analysis:
            analysis.status = AnalysisStatus.FAILED
            analysis.content = f"Analysis failed: {str(e)}"
            db.commit()


@router.get("/", response_model=List[AnalysisResponse])
async def list_analyses(
    folder_id: Optional[int] = None,
    analysis_type: Optional[AnalysisType] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    List all analyses for current organization, optionally filtered by folder or type.
    """
    query = db.query(AnalysisModel).join(FolderModel).join(FundModel).filter(
        FundModel.organization_id == current_organization.id
    )
    
    if folder_id:
        query = query.filter(AnalysisModel.folder_id == folder_id)
    
    if analysis_type:
        query = query.filter(AnalysisModel.analysis_type == analysis_type)
    
    analyses = query.offset(skip).limit(limit).all()
    
    return [
        AnalysisResponse(
            id=analysis.id,
            title=analysis.title,
            analysis_type=analysis.analysis_type,
            status=analysis.status,
            content=analysis.content,
            summary=analysis.summary,
            key_insights=analysis.key_insights,
            recommendations=analysis.recommendations,
            confidence_score=analysis.confidence_score,
            source_document_id=analysis.source_document_id,
            openai_assistant_id=analysis.openai_assistant_id,
            openai_thread_id=analysis.openai_thread_id,
            openai_run_id=analysis.openai_run_id,
            folder_id=analysis.folder_id,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
            completed_at=analysis.completed_at,
            folder_name=analysis.folder.name if analysis.folder else None,
            source_document_name=analysis.source_document.original_filename if analysis.source_document else None
        )
        for analysis in analyses
    ]


@router.post("/", response_model=AnalysisResponse)
async def create_analysis(
    analysis_data: AnalysisCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Create a new AI analysis.
    """
    # Verify folder belongs to current organization
    folder = db.query(FolderModel).join(FundModel).filter(
        FolderModel.id == analysis_data.folder_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Folder not found"
        )
    
    # Verify source document if provided
    if analysis_data.source_document_id:
        document = db.query(DocumentModel).join(FolderModel).join(FundModel).filter(
            DocumentModel.id == analysis_data.source_document_id,
            FundModel.organization_id == current_organization.id
        ).first()
        
        if not document:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Source document not found"
            )
    
    # Create analysis record
    db_analysis = AnalysisModel(
        title=analysis_data.title,
        analysis_type=analysis_data.analysis_type,
        status=AnalysisStatus.PENDING,
        content=analysis_data.content,
        summary=analysis_data.summary,
        key_insights=analysis_data.key_insights,
        recommendations=analysis_data.recommendations,
        confidence_score=analysis_data.confidence_score,
        source_document_id=analysis_data.source_document_id,
        folder_id=analysis_data.folder_id
    )
    
    db.add(db_analysis)
    db.commit()
    db.refresh(db_analysis)
    
    # Start background analysis if source document is provided
    if analysis_data.source_document_id:
        document_ids = [analysis_data.source_document_id]
        background_tasks.add_task(
            process_analysis_background,
            db_analysis.id,
            document_ids,
            analysis_data.analysis_type,
            db
        )
    
    return AnalysisResponse(
        id=db_analysis.id,
        title=db_analysis.title,
        analysis_type=db_analysis.analysis_type,
        status=db_analysis.status,
        content=db_analysis.content,
        summary=db_analysis.summary,
        key_insights=db_analysis.key_insights,
        recommendations=db_analysis.recommendations,
        confidence_score=db_analysis.confidence_score,
        source_document_id=db_analysis.source_document_id,
        openai_assistant_id=db_analysis.openai_assistant_id,
        openai_thread_id=db_analysis.openai_thread_id,
        openai_run_id=db_analysis.openai_run_id,
        folder_id=db_analysis.folder_id,
        created_at=db_analysis.created_at,
        updated_at=db_analysis.updated_at,
        completed_at=db_analysis.completed_at,
        folder_name=folder.name,
        source_document_name=db_analysis.source_document.original_filename if db_analysis.source_document else None
    )


@router.get("/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Get a specific analysis by ID.
    """
    analysis = db.query(AnalysisModel).join(FolderModel).join(FundModel).filter(
        AnalysisModel.id == analysis_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    return AnalysisResponse(
        id=analysis.id,
        title=analysis.title,
        analysis_type=analysis.analysis_type,
        status=analysis.status,
        content=analysis.content,
        summary=analysis.summary,
        key_insights=analysis.key_insights,
        recommendations=analysis.recommendations,
        confidence_score=analysis.confidence_score,
        source_document_id=analysis.source_document_id,
        openai_assistant_id=analysis.openai_assistant_id,
        openai_thread_id=analysis.openai_thread_id,
        openai_run_id=analysis.openai_run_id,
        folder_id=analysis.folder_id,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
        completed_at=analysis.completed_at,
        folder_name=analysis.folder.name if analysis.folder else None,
        source_document_name=analysis.source_document.original_filename if analysis.source_document else None
    )


@router.post("/{analysis_id}/regenerate")
async def regenerate_analysis(
    analysis_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Regenerate an existing analysis.
    """
    analysis = db.query(AnalysisModel).join(FolderModel).join(FundModel).filter(
        AnalysisModel.id == analysis_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    if not analysis.source_document_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot regenerate analysis without source document"
        )
    
    # Reset analysis status
    analysis.status = AnalysisStatus.PENDING
    analysis.content = None
    analysis.summary = None
    analysis.key_insights = None
    analysis.recommendations = None
    analysis.confidence_score = None
    analysis.completed_at = None
    db.commit()
    
    # Start background regeneration
    document_ids = [analysis.source_document_id]
    background_tasks.add_task(
        process_analysis_background,
        analysis.id,
        document_ids,
        analysis.analysis_type,
        db
    )
    
    return {"message": "Analysis regeneration started"}


@router.delete("/{analysis_id}")
async def delete_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """
    Delete an analysis.
    """
    analysis = db.query(AnalysisModel).join(FolderModel).join(FundModel).filter(
        AnalysisModel.id == analysis_id,
        FundModel.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analysis not found"
        )
    
    db.delete(analysis)
    db.commit()
    
    return {"message": "Analysis deleted successfully"}

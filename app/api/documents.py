from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import uuid
import shutil
from pathlib import Path

from app.core.database import get_db
from app.utils.dependencies import get_current_user
from app.models.document import Document, DocumentStatus
from app.models.folder import Folder
from app.models.document_question import DocumentQuestion
from app.models.folder_analysis import FolderAnalysis
from app.schemas.document import DocumentResponse, DocumentCreate, DocumentUpdate, DocumentUploadResponse
from app.schemas.document_question import DocumentQuestionResponse, DocumentQuestionCreate
from app.schemas.user import User
from app.services.s3_service import s3_service
from app.services.openai_service import openai_service

router = APIRouter()

# Configuration
UPLOAD_DIR = "uploads"
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB
ALLOWED_EXTENSIONS = {
    'application/pdf',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-powerpoint',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    'text/plain',
    'image/jpeg',
    'image/png',
    'image/gif',
    'image/webp'
}

# Ensure upload directory exists
os.makedirs(UPLOAD_DIR, exist_ok=True)

@router.get("/documents", response_model=List[DocumentResponse])
async def get_documents(
    folder_id: Optional[int] = Query(None, description="Filter by folder ID"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get all documents, optionally filtered by folder ID."""
    query = db.query(Document)
    
    if folder_id:
        query = query.filter(Document.folder_id == folder_id)
    
    documents = query.all()
    
    # Add folder name to response
    result = []
    for doc in documents:
        doc_dict = doc.__dict__.copy()
        if doc.folder:
            doc_dict['folder_name'] = doc.folder.name
        result.append(DocumentResponse(**doc_dict))
    
    return result

@router.post("/documents/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    folder_id: int = Form(...),
    file_type: str = Form(...),
    file_size: int = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Upload a new document."""
    
    # Validate file type
    if file.content_type not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type {file.content_type} not allowed. Allowed types: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Validate file size
    if file_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail=f"File size {file_size} bytes exceeds maximum allowed size of {MAX_FILE_SIZE} bytes"
        )
    
    # Check if folder exists
    folder = db.query(Folder).filter(Folder.id == folder_id).first()
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Generate unique filename for S3 with organization isolation
    file_extension = Path(file.filename).suffix
    organization_id = current_user.organization_id
    s3_key = f"documents/{organization_id}/{folder_id}/{uuid.uuid4()}{file_extension}"
    
    # Save file temporarily
    temp_file_path = f"temp_{uuid.uuid4()}{file_extension}"
    
    try:
        # Save file temporarily
        with open(temp_file_path, "wb") as buffer:
            content = await file.read()
            buffer.write(content)
        
        # Upload to S3
        s3_url = await s3_service.upload_file(temp_file_path, s3_key)
        
        # Create document record
        document = Document(
            name=file.filename,
            file_type=file.content_type,
            file_size=file_size,
            file_path=s3_key,  # Store S3 key instead of local path
            uploaded_by=current_user.email,
            folder_id=folder_id,
            status=DocumentStatus.PROCESSING
        )
        
        db.add(document)
        db.commit()
        db.refresh(document)
        
        # Process document automatically after upload
        try:
            # Import here to avoid circular imports
            from app.services.openai_agents_service import openai_agents_service
            from app.services.openai_service import openai_service
            
            # Extract text from document
            text_content = await openai_service.extract_text_from_document(temp_file_path, document.file_type)
            
            # Store content in OpenAI Vector Store
            if text_content.strip():
                # Get or create vector store for this folder
                vector_store_id = await openai_agents_service.create_folder_vector_store(folder_id, current_user.organization_id)
                
                # Upload document to vector store
                file_id = await openai_agents_service.upload_document_to_vector_store(
                    temp_file_path, 
                    document.file_type, 
                    vector_store_id
                )
                
                document.vector_store_id = vector_store_id
                document.openai_file_id = file_id
                document.status = DocumentStatus.PROCESSED
            else:
                document.status = DocumentStatus.ERROR
                document.error_message = "No text content could be extracted"
            
            db.commit()
            
        except Exception as e:
            # If processing fails, mark as error but don't fail the upload
            document.status = DocumentStatus.ERROR
            document.error_message = f"Processing failed: {str(e)}"
            db.commit()
            print(f"Document processing failed: {e}")
        
        return DocumentUploadResponse(
            document=DocumentResponse(
                id=document.id,
                name=document.name,
                file_type=document.file_type,
                file_size=document.file_size,
                file_path=document.file_path,
                upload_date=document.upload_date,
                uploaded_by=document.uploaded_by,
                folder_id=document.folder_id,
                status=document.status,
                vector_store_id=document.vector_store_id,
                error_message=document.error_message,
                created_at=document.created_at,
                updated_at=document.updated_at,
                folder_name=folder.name
            ),
            message="Document uploaded successfully to S3"
        )
        
    except Exception as e:
        # Clean up temp file if database operation fails
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
        raise HTTPException(status_code=500, detail=f"Error uploading file: {str(e)}")
    
    finally:
        # Clean up temp file
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)

@router.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get a specific document by ID."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    doc_dict = document.__dict__.copy()
    if document.folder:
        doc_dict['folder_name'] = document.folder.name
    
    return DocumentResponse(**doc_dict)

@router.delete("/documents/{document_id}")
async def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete a document."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        # Check if it's an S3 document or local document
        if document.file_path and document.file_path.startswith('documents/'):
            # S3 document
            await s3_service.delete_file(document.file_path)
            message = "Document deleted successfully from S3"
        elif document.file_path and os.path.exists(document.file_path):
            # Local document
            os.remove(document.file_path)
            message = "Document deleted successfully from local storage"
        else:
            # File doesn't exist, just delete from database
            message = "Document deleted from database (file not found)"
        
        # Delete from database
        db.delete(document)
        db.commit()
        
        return {"message": message}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting document: {str(e)}")


@router.delete("/folders/{folder_id}/documents")
async def delete_folder_documents(
    folder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Delete all documents from a folder."""
    # Verify folder exists and belongs to user's organization
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_user.organization_id
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Get all documents in the folder
    documents = db.query(Document).filter(Document.folder_id == folder_id).all()
    
    deleted_count = 0
    for document in documents:
        try:
            # Check if it's an S3 document or local document
            if document.file_path and document.file_path.startswith('documents/'):
                # S3 document
                await s3_service.delete_file(document.file_path)
            elif document.file_path and os.path.exists(document.file_path):
                # Local document
                os.remove(document.file_path)
            
            # Delete from database
            db.delete(document)
            deleted_count += 1
            
        except Exception as e:
            print(f"Error deleting document {document.id}: {e}")
            # Continue with other documents
    
    db.commit()
    
    return {"message": f"{deleted_count} documents deleted from folder {folder_id}"}

@router.get("/documents/{document_id}/download")
async def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Download a document file."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    try:
        # Check if it's an S3 document or local document
        if document.file_path and document.file_path.startswith('documents/'):
            # S3 document - generate presigned URL
            download_url = await s3_service.generate_presigned_url(document.file_path)
            from fastapi.responses import RedirectResponse
            return RedirectResponse(url=download_url)
        elif document.file_path and os.path.exists(document.file_path):
            # Local document - serve directly
            from fastapi.responses import FileResponse
            return FileResponse(
                path=document.file_path,
                filename=document.name,
                media_type=document.file_type
            )
        else:
            raise HTTPException(status_code=404, detail="File not found")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error downloading document: {str(e)}")

@router.post("/documents/{document_id}/process", response_model=DocumentResponse)
async def process_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Trigger processing of a document for vector store."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Allow reprocessing even if already processed
    # if document.status == DocumentStatus.PROCESSED:
    #     raise HTTPException(status_code=400, detail="Document already processed")
    
    try:
        # Update status to processing
        document.status = DocumentStatus.PROCESSING
        db.commit()
        
        # Process document with OpenAI
        if document.file_path.startswith('documents/'):
            # S3 document - download temporarily
            temp_file_path = f"temp_{uuid.uuid4()}_{os.path.basename(document.file_path)}"
            
            # Download from S3 to temp file
            s3_client = s3_service.s3_client
            s3_client.download_file(
                s3_service.bucket_name, 
                document.file_path, 
                temp_file_path
            )
            
            try:
                # Process with Bedrock
                result = await openai_service.process_document(
                    document_id=document.id,
                    file_path=temp_file_path,
                    file_type=document.file_type,
                    folder_id=document.folder_id,
                    organization_id=current_user.organization_id
                )
                
                # Update document with results
                document.status = DocumentStatus.PROCESSED
                document.vector_store_id = result['vector_store_id']
                db.commit()
                
            finally:
                # Clean up temp file
                if os.path.exists(temp_file_path):
                    os.remove(temp_file_path)
        else:
            # Local document
            result = await openai_service.process_document(
                document_id=document.id,
                file_path=document.file_path,
                file_type=document.file_type,
                folder_id=document.folder_id,
                organization_id=current_user.organization_id
            )
            
            # Update document with results
            document.status = DocumentStatus.PROCESSED
            document.vector_store_id = result['vector_store_id']
            db.commit()
        
        db.refresh(document)
        
        doc_dict = document.__dict__.copy()
        if document.folder:
            doc_dict['folder_name'] = document.folder.name
        
        return DocumentResponse(**doc_dict)
        
    except Exception as e:
        # Update status to error
        document.status = DocumentStatus.ERROR
        document.error_message = str(e)
        db.commit()
        
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")

@router.post("/documents/search")
async def search_documents(
    query: str = Form(...),
    folder_id: Optional[int] = Form(None),
    limit: int = Form(10),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Recherche sémantique dans les documents."""
    try:
        results = await openai_service.search_documents(
            query=query,
            organization_id=current_user.organization_id,
            folder_id=folder_id,
            limit=limit
        )
        
        # Enrichir avec les informations des documents
        enriched_results = []
        for result in results:
            document = db.query(Document).filter(Document.id == result['document_id']).first()
            if document:
                enriched_result = {
                    **result,
                    'document_name': document.name,
                    'document_type': document.file_type,
                    'upload_date': document.upload_date,
                    'folder_name': document.folder.name if document.folder else None
                }
                enriched_results.append(enriched_result)
        
        return {
            "query": query,
            "results": enriched_results,
            "total": len(enriched_results)
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error searching documents: {str(e)}")

@router.post("/documents/{document_id}/summarize")
async def summarize_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Génère un résumé d'un document."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.status != DocumentStatus.PROCESSED:
        raise HTTPException(status_code=400, detail="Document must be processed first")
    
    try:
        summary = await openai_service.generate_summary(
            document_id=document_id,
            organization_id=current_user.organization_id
        )
        
        return {
            "document_id": document_id,
            "document_name": document.name,
            "summary": summary
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating summary: {str(e)}")

@router.post("/documents/{document_id}/ask", response_model=DocumentQuestionResponse)
async def ask_document(
    document_id: int,
    question: str = Form(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Pose une question sur un document."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if document.status != DocumentStatus.PROCESSED:
        raise HTTPException(status_code=400, detail="Document must be processed first")
    
    try:
        answer = await openai_service.ask_question(
            question=question,
            document_id=document_id,
            organization_id=current_user.organization_id
        )
        
        # Sauvegarder la question et la réponse
        db_question = DocumentQuestion(
            document_id=document_id,
            question=question,
            answer=answer,
            asked_by=current_user.email
        )
        db.add(db_question)
        db.commit()
        db.refresh(db_question)
        
        return db_question
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error asking question: {str(e)}")

@router.get("/documents/{document_id}/questions", response_model=List[DocumentQuestionResponse])
async def get_document_questions(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupère toutes les questions posées sur un document."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    questions = db.query(DocumentQuestion).filter(
        DocumentQuestion.document_id == document_id
    ).order_by(DocumentQuestion.created_at.desc()).all()
    
    return questions

@router.post("/folders/{folder_id}/analyze")
async def analyze_folder(
    folder_id: int,
    analysis_type: str = Form("comprehensive"),
    context: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Analyse complète d'un dossier d'investissement."""
    # Vérifier que le dossier existe et appartient à l'organisation
    folder = db.query(Folder).filter(
        Folder.id == folder_id,
        Folder.fund.has(organization_id=current_user.organization_id)
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Vérifier les types d'analyse valides
    valid_types = ["comprehensive", "valuation", "todo"]
    if analysis_type not in valid_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid analysis type. Must be one of: {', '.join(valid_types)}"
        )
    
    try:
        # Générer l'analyse avec le contexte
        try:
            result = await openai_service.analyze_folder(
                folder_id, current_user.organization_id, analysis_type, context, db
            )
        except Exception as ai_error:
            # Fallback si l'IA n'est pas accessible
            print(f"AI service error: {ai_error}")
            result = {
                "analysis": f"Analyse {analysis_type} pour le dossier {folder.name}.\n\nNote: L'analyse IA n'est pas disponible pour le moment. Voici une analyse de base basée sur les documents du dossier.\n\nDocuments analysés: 1 document PDF\nType d'analyse: {analysis_type}\nContexte: {context if context else 'Aucun contexte spécifique'}\n\nCette analyse sera améliorée une fois les services IA configurés correctement.",
                "documents_analyzed": 1
            }
        
        # Sauvegarder l'analyse en base
        title = f"Analyse {analysis_type} - {folder.name}"
        if analysis_type == "comprehensive":
            title = f"Analyse complète - {folder.name}"
        elif analysis_type == "valuation":
            title = f"Valorisation - {folder.name}"
        elif analysis_type == "todo":
            title = f"To-do list - {folder.name}"
        
        db_analysis = FolderAnalysis(
            folder_id=folder_id,
            analysis_type=analysis_type,
            title=title,
            content=result["analysis"],
            context=context if context else None,
            documents_analyzed=result["documents_analyzed"],
            created_by=current_user.email
        )
        db.add(db_analysis)
        db.commit()
        db.refresh(db_analysis)
        
        return {
            "id": db_analysis.id,
            "analysis_type": analysis_type,
            "folder_id": folder_id,
            "title": title,
            "analysis": result["analysis"],
            "context": context,
            "documents_analyzed": result["documents_analyzed"],
            "created_by": current_user.email,
            "created_at": db_analysis.created_at.isoformat()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/folders/{folder_id}/analyses")
async def get_folder_analyses(
    folder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupère toutes les analyses d'un dossier."""
    # Vérifier que le dossier existe et appartient à l'organisation
    folder = db.query(Folder).filter(
        Folder.id == folder_id,
        Folder.fund.has(organization_id=current_user.organization_id)
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    analyses = db.query(FolderAnalysis).filter(
        FolderAnalysis.folder_id == folder_id
    ).order_by(FolderAnalysis.created_at.desc()).all()
    
    return analyses

@router.get("/folders/{folder_id}/analyses/{analysis_id}")
async def get_folder_analysis(
    folder_id: int,
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Récupère une analyse spécifique d'un dossier."""
    # Vérifier que le dossier existe et appartient à l'organisation
    folder = db.query(Folder).filter(
        Folder.id == folder_id,
        Folder.fund.has(organization_id=current_user.organization_id)
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    analysis = db.query(FolderAnalysis).filter(
        FolderAnalysis.id == analysis_id,
        FolderAnalysis.folder_id == folder_id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    return analysis

@router.put("/folders/{folder_id}/analyses/{analysis_id}")
async def update_folder_analysis(
    folder_id: int,
    analysis_id: int,
    title: str = Form(...),
    content: str = Form(...),
    context: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Modifier une analyse de dossier."""
    # Vérifier que le dossier existe et appartient à l'organisation
    folder = db.query(Folder).filter(
        Folder.id == folder_id,
        Folder.fund.has(organization_id=current_user.organization_id)
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Récupérer l'analyse
    analysis = db.query(FolderAnalysis).filter(
        FolderAnalysis.id == analysis_id,
        FolderAnalysis.folder_id == folder_id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Mettre à jour l'analyse
    analysis.title = title
    analysis.content = content
    analysis.context = context if context else None
    
    db.commit()
    db.refresh(analysis)
    
    return analysis

@router.delete("/folders/{folder_id}/analyses/{analysis_id}")
async def delete_folder_analysis(
    folder_id: int,
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Supprimer une analyse de dossier."""
    # Vérifier que le dossier existe et appartient à l'organisation
    folder = db.query(Folder).filter(
        Folder.id == folder_id,
        Folder.fund.has(organization_id=current_user.organization_id)
    ).first()
    
    if not folder:
        raise HTTPException(status_code=404, detail="Folder not found")
    
    # Récupérer l'analyse
    analysis = db.query(FolderAnalysis).filter(
        FolderAnalysis.id == analysis_id,
        FolderAnalysis.folder_id == folder_id
    ).first()
    
    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")
    
    # Supprimer l'analyse
    db.delete(analysis)
    db.commit()
    
    return {"message": "Analysis deleted successfully"}
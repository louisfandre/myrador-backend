from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional
from app.models.document import DocumentStatus

class DocumentBase(BaseModel):
    name: str = Field(..., description="Document name")
    file_type: str = Field(..., description="MIME type of the file")
    file_size: int = Field(..., description="File size in bytes")
    folder_id: int = Field(..., description="ID of the folder this document belongs to")

class DocumentCreate(DocumentBase):
    uploaded_by: str = Field(..., description="User who uploaded the document")

class DocumentUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[DocumentStatus] = None
    vector_store_id: Optional[str] = None
    error_message: Optional[str] = None

class DocumentResponse(DocumentBase):
    id: int
    file_path: str
    upload_date: datetime
    uploaded_by: str
    status: DocumentStatus
    vector_store_id: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    folder_name: Optional[str] = None

    class Config:
        from_attributes = True

class DocumentUploadResponse(BaseModel):
    document: DocumentResponse
    message: str
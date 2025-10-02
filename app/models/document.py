from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base

class DocumentStatus(str, enum.Enum):
    PROCESSING = "processing"
    PROCESSED = "processed"
    ERROR = "error"

class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    file_type = Column(String(100), nullable=False)
    file_size = Column(Integer, nullable=False)
    file_path = Column(String(500), nullable=False)
    upload_date = Column(DateTime(timezone=True), server_default=func.now())
    uploaded_by = Column(String(100), nullable=False)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    status = Column(Enum(DocumentStatus), default=DocumentStatus.PROCESSING)
    vector_store_id = Column(String(255), nullable=True)
    openai_file_id = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    # Relationships
    folder = relationship("Folder", back_populates="documents")
    questions = relationship("DocumentQuestion", back_populates="document", cascade="all, delete-orphan")
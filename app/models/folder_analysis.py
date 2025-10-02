from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class FolderAnalysis(Base):
    __tablename__ = "folder_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    analysis_type = Column(String(50), nullable=False)  # comprehensive, valuation, todo
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    context = Column(Text, nullable=True)  # Contexte fourni par l'utilisateur
    documents_analyzed = Column(Integer, default=0)
    created_by = Column(String(255), nullable=False)  # Email de l'utilisateur
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relation avec le dossier
    folder = relationship("Folder", back_populates="folder_analyses")

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base

class DocumentQuestion(Base):
    __tablename__ = "document_questions"
    
    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    asked_by = Column(String(255), nullable=False)  # Email de l'utilisateur
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relation avec le document
    document = relationship("Document", back_populates="questions")

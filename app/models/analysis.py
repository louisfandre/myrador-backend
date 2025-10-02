"""
Analysis model for AI-generated insights and reports.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class AnalysisType(str, enum.Enum):
    """Analysis type enumeration."""
    MARKET_ANALYSIS = "market_analysis"
    FINANCIAL_ANALYSIS = "financial_analysis"
    VALUATION = "valuation"
    COMPETITIVE_ANALYSIS = "competitive_analysis"
    RISK_ASSESSMENT = "risk_assessment"
    EXECUTIVE_SUMMARY = "executive_summary"
    CUSTOM = "custom"


class AnalysisStatus(str, enum.Enum):
    """Analysis status enumeration."""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Analysis(Base):
    """Analysis model for AI-generated insights."""
    
    __tablename__ = "analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    analysis_type = Column(Enum(AnalysisType), nullable=False)
    status = Column(Enum(AnalysisStatus), default=AnalysisStatus.PENDING)
    
    # AI-generated content
    content = Column(Text)  # Main analysis content
    summary = Column(Text)  # Executive summary
    key_insights = Column(JSON)  # JSON array of key insights
    recommendations = Column(JSON)  # JSON array of recommendations
    confidence_score = Column(String(10))  # AI confidence score
    
    # Source information
    source_document_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    source_document = relationship("Document")
    
    # OpenAI information
    openai_assistant_id = Column(String(100))
    openai_thread_id = Column(String(100))
    openai_run_id = Column(String(100))
    
    # Folder relationship
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    folder = relationship("Folder", back_populates="analyses")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True))
    
    def __repr__(self):
        return f"<Analysis(id={self.id}, title='{self.title}', type='{self.analysis_type}')>"

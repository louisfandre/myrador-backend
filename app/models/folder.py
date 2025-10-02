"""
Folder model representing deal folders within a fund.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class FolderStatus(str, enum.Enum):
    """Folder status enumeration."""
    ACTIVE = "active"
    CLOSED = "closed"
    ON_HOLD = "on_hold"
    REJECTED = "rejected"


class Folder(Base):
    """Folder model representing a deal folder."""
    
    __tablename__ = "folders"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    status = Column(Enum(FolderStatus), default=FolderStatus.ACTIVE)
    
    # Company information
    company_name = Column(String(255))
    company_website = Column(String(255))
    company_linkedin = Column(String(255))
    company_description = Column(Text)
    
    # Deal information
    deal_stage = Column(String(100))  # e.g., "Initial Review", "Due Diligence", "Term Sheet"
    target_investment = Column(String(100))  # Investment amount or range
    sector = Column(String(100))
    geography = Column(String(100))
    
    # Fund relationship
    fund_id = Column(Integer, ForeignKey("funds.id"), nullable=False)
    fund = relationship("Fund", back_populates="folders")
    
    # Relationships
    documents = relationship("Document", back_populates="folder")
    analyses = relationship("Analysis", back_populates="folder")
    company_metadata = relationship("CompanyMetadata", back_populates="folder", uselist=False)
    folder_analyses = relationship("FolderAnalysis", back_populates="folder", cascade="all, delete-orphan")
    
    # New agent relationships
    agents = relationship("Agent", back_populates="folder", cascade="all, delete-orphan")
    agent_analyses = relationship("AgentAnalysis", back_populates="folder", cascade="all, delete-orphan")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Folder(id={self.id}, name='{self.name}', company_name='{self.company_name}')>"

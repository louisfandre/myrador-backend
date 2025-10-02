"""
Company metadata model for storing structured company information.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class CompanyMetadata(Base):
    """Company metadata model for structured company information."""
    
    __tablename__ = "company_metadata"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Basic company information
    company_name = Column(String(255), nullable=False)
    legal_name = Column(String(255))
    website = Column(String(255))
    linkedin_url = Column(String(255))
    industry = Column(String(100))
    sector = Column(String(100))
    sub_sector = Column(String(100))
    
    # Company details
    founded_year = Column(Integer)
    employee_count = Column(String(50))  # e.g., "10-50", "50-200"
    revenue_range = Column(String(50))  # e.g., "1M-10M", "10M-50M"
    headquarters = Column(String(255))
    countries_operating = Column(JSON)  # Array of countries
    
    # Financial information
    last_funding_round = Column(String(100))
    total_funding = Column(Numeric(15, 2))
    valuation = Column(Numeric(15, 2))
    currency = Column(String(3), default="EUR")
    
    # Leadership information
    ceo_name = Column(String(255))
    ceo_linkedin = Column(String(255))
    cto_name = Column(String(255))
    cto_linkedin = Column(String(255))
    founders = Column(JSON)  # Array of founder information
    
    # Contact information
    contact_email = Column(String(255))
    contact_phone = Column(String(50))
    
    # Additional data
    description = Column(Text)
    business_model = Column(Text)
    key_metrics = Column(JSON)  # Key business metrics
    competitors = Column(JSON)  # Array of competitor names
    investors = Column(JSON)  # Array of investor information
    
    # Folder relationship
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False, unique=True)
    folder = relationship("Folder", back_populates="company_metadata")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<CompanyMetadata(id={self.id}, company_name='{self.company_name}')>"

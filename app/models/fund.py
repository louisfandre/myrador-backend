"""
Fund model representing investment funds within an organization.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Fund(Base):
    """Fund model representing an investment fund."""
    
    __tablename__ = "funds"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    description = Column(Text)
    fund_type = Column(String(100))  # e.g., "Venture Capital", "Private Equity", "Hedge Fund"
    target_size = Column(Numeric(15, 2))  # Target fund size in currency
    currency = Column(String(3), default="EUR")  # ISO currency code
    vintage_year = Column(Integer)  # Year the fund was launched
    
    # Organization relationship
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=False)
    organization = relationship("Organization", back_populates="funds")
    
    # Relationships
    folders = relationship("Folder", back_populates="fund")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Fund(id={self.id}, name='{self.name}', organization_id={self.organization_id})>"

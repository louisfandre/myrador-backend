"""
Organization model for multi-tenant architecture.
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.core.database import Base


class Organization(Base):
    """Organization model representing a client (fund or investment bank)."""
    
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    subdomain = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(Text)
    website = Column(String(255))
    logo_url = Column(String(500))
    is_active = Column(Boolean, default=True)
    
    # Multi-tenant settings
    custom_domain = Column(String(255), unique=True, nullable=True)
    
    # Relationships
    users = relationship("User", back_populates="organization")
    funds = relationship("Fund", back_populates="organization")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Organization(id={self.id}, name='{self.name}', subdomain='{self.subdomain}')>"

#!/usr/bin/env python3
"""
Script to create Demo organization and admin user for production.
"""
import os
import sys
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models.organization import Organization
from app.models.user import User
from app.models.fund import Fund
from app.models.folder import Folder
from app.models.document import Document
from app.models.analysis import Analysis
from app.models.folder_analysis import FolderAnalysis
from app.models.document_question import DocumentQuestion
from app.models.metadata import CompanyMetadata
from app.core.security import get_password_hash
from app.core.config import settings

def create_demo_organization():
    """Create Demo organization and admin user."""
    db = SessionLocal()
    
    try:
        # Check if Demo organization already exists
        existing_org = db.query(Organization).filter(Organization.subdomain == "demo").first()
        if existing_org:
            print("Demo organization already exists!")
            return existing_org.id
        
        # Create Demo organization
        demo_org = Organization(
            name="Demo",
            subdomain="demo",
            description="Organisation de démonstration pour les tests",
            website="https://demo.myrador.io",
            is_active=True
        )
        db.add(demo_org)
        db.commit()
        db.refresh(demo_org)
        
        print(f"✅ Created Demo organization with ID: {demo_org.id}")
        
        # Check if admin user already exists
        existing_user = db.query(User).filter(User.email == "admin@demo.myrador.io").first()
        if existing_user:
            print("Admin user already exists!")
            return demo_org.id
        
        # Create admin user
        admin_user = User(
            email="admin@demo.myrador.io",
            first_name="Admin",
            last_name="Demo",
            hashed_password=get_password_hash("admin123"),
            is_active=True,
            is_superuser=True,
            organization_id=demo_org.id
        )
        db.add(admin_user)
        db.commit()
        db.refresh(admin_user)
        
        print(f"✅ Created admin user with ID: {admin_user.id}")
        print(f"📧 Email: admin@demo.myrador.io")
        print(f"🔑 Password: admin123")
        print(f"🏢 Organization: Demo (demo.myrador.io)")
        
        return demo_org.id
        
    except Exception as e:
        print(f"❌ Error creating Demo organization: {e}")
        db.rollback()
        return None
    finally:
        db.close()

if __name__ == "__main__":
    print("🚀 Creating Demo organization and admin user...")
    org_id = create_demo_organization()
    if org_id:
        print("✅ Setup completed successfully!")
    else:
        print("❌ Setup failed!")
        sys.exit(1)

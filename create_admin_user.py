#!/usr/bin/env python3
"""
Script to create admin user for Demo organization.
"""
import os
import sys
from sqlalchemy.orm import Session
from app.core.database import SessionLocal, engine
from app.models.organization import Organization
from app.models.user import User
from app.core.security import get_password_hash

def create_admin_user():
    """Create admin user for Demo organization."""
    db = SessionLocal()
    try:
        # Find Demo organization
        demo_org = db.query(Organization).filter(Organization.subdomain == "demo").first()
        if not demo_org:
            print("❌ Demo organization not found!")
            return False
        
        print(f"✅ Found Demo organization: {demo_org.id}")
        
        # Check if admin user already exists
        existing_user = db.query(User).filter(User.email == "admin@demo.myrador.io").first()
        if existing_user:
            print("✅ Admin user already exists!")
            return True
        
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
        
        return True
        
    except Exception as e:
        print(f"❌ Error creating admin user: {e}")
        db.rollback()
        return False
    finally:
        db.close()

if __name__ == "__main__":
    success = create_admin_user()
    if success:
        print("✅ Setup completed successfully!")
    else:
        print("❌ Setup failed!")

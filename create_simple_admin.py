#!/usr/bin/env python3
"""
Simple script to create admin user without complex imports.
"""
import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext

# Database connection
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./test.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_admin_user():
    """Create admin user for Demo organization."""
    db = SessionLocal()
    try:
        # Find Demo organization
        result = db.execute(text("SELECT id FROM organizations WHERE subdomain = 'demo'"))
        demo_org = result.fetchone()
        if not demo_org:
            print("❌ Demo organization not found!")
            return False
        
        org_id = demo_org[0]
        print(f"✅ Found Demo organization: {org_id}")
        
        # Check if admin user already exists
        result = db.execute(text("SELECT id FROM users WHERE email = 'admin@demo.myrador.io'"))
        existing_user = result.fetchone()
        if existing_user:
            print("✅ Admin user already exists!")
            return True
        
        # Create admin user
        hashed_password = get_password_hash("admin123")
        db.execute(text("""
            INSERT INTO users (email, first_name, last_name, hashed_password, is_active, is_superuser, organization_id, created_at, updated_at)
            VALUES (:email, :first_name, :last_name, :hashed_password, :is_active, :is_superuser, :organization_id, NOW(), NOW())
        """), {
            "email": "admin@demo.myrador.io",
            "first_name": "Admin",
            "last_name": "Demo",
            "hashed_password": hashed_password,
            "is_active": True,
            "is_superuser": True,
            "organization_id": org_id
        })
        db.commit()
        
        print(f"✅ Created admin user successfully!")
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

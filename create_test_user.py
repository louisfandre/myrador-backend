#!/usr/bin/env python3
"""
Script to create a test user for debugging authentication issues.
"""
import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from passlib.context import CryptContext
from app.models.user import User
from app.models.organization import Organization

# Database setup
DATABASE_URL = "sqlite:///./myrador.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def create_test_user():
    db = SessionLocal()
    try:
        # Check if organization exists
        org = db.query(Organization).filter(Organization.name == "Demo Organization").first()
        if not org:
            org = Organization(
                name="Demo Organization",
                domain="demo.myrador.com"
            )
            db.add(org)
            db.commit()
            db.refresh(org)
        
        # Check if user exists
        existing_user = db.query(User).filter(User.email == "test@demo.myrador.com").first()
        if existing_user:
            print("User already exists, updating password...")
            existing_user.hashed_password = pwd_context.hash("test123")
            db.commit()
            print("Password updated successfully!")
        else:
            # Create new user
            user = User(
                email="test@demo.myrador.com",
                hashed_password=pwd_context.hash("test123"),
                first_name="Test",
                last_name="User",
                is_active=True,
                is_superuser=True,
                organization_id=org.id
            )
            db.add(user)
            db.commit()
            print("User created successfully!")
        
        print(f"Email: test@demo.myrador.com")
        print(f"Password: test123")
        
    except Exception as e:
        print(f"Error: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    create_test_user()

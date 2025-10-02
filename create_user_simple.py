#!/usr/bin/env python3
"""
Simple script to create a test user using direct SQLite.
"""
import sqlite3
import bcrypt

def create_test_user():
    # Connect to database
    conn = sqlite3.connect('myrador.db')
    cursor = conn.cursor()
    
    try:
        # Check if organization exists
        cursor.execute("SELECT id FROM organizations WHERE name = 'Demo Organization'")
        org = cursor.fetchone()
        
        if not org:
            cursor.execute("INSERT INTO organizations (name, domain) VALUES (?, ?)", 
                         ("Demo Organization", "demo.myrador.com"))
            org_id = cursor.lastrowid
        else:
            org_id = org[0]
        
        # Hash password
        password = "test123"
        hashed = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = ?", ("test@demo.myrador.com",))
        existing_user = cursor.fetchone()
        
        if existing_user:
            print("User already exists, updating password...")
            cursor.execute("UPDATE users SET hashed_password = ? WHERE email = ?", 
                         (hashed, "test@demo.myrador.com"))
        else:
            print("Creating new user...")
            cursor.execute("""
                INSERT INTO users (email, hashed_password, first_name, last_name, is_active, is_superuser, organization_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ("test@demo.myrador.com", hashed, "Test", "User", True, True, org_id))
        
        conn.commit()
        print("User created/updated successfully!")
        print(f"Email: test@demo.myrador.com")
        print(f"Password: test123")
        
    except Exception as e:
        print(f"Error: {e}")
        conn.rollback()
    finally:
        conn.close()

if __name__ == "__main__":
    create_test_user()

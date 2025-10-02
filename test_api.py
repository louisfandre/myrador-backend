#!/usr/bin/env python3
"""
Test script to verify API endpoints are working correctly.
"""
import requests
import json
import sys
import os
from typing import Dict, Any

# Configuration
BASE_URL = "https://myrador-api-5e3fe15df777.herokuapp.com"
API_BASE = f"{BASE_URL}/api/v1"

def test_health():
    """Test health endpoint."""
    print("🔍 Testing health endpoint...")
    try:
        response = requests.get(f"{BASE_URL}/health")
        if response.status_code == 200:
            print("✅ Health endpoint working")
            return True
        else:
            print(f"❌ Health endpoint failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Health endpoint error: {e}")
        return False

def test_login():
    """Test login endpoint."""
    print("🔍 Testing login endpoint...")
    try:
        response = requests.post(
            f"{API_BASE}/auth/login",
            json={
                "email": "admin@demo.myrador.io",
                "password": "admin123"
            }
        )
        if response.status_code == 200:
            data = response.json()
            token = data.get("access_token")
            print("✅ Login successful")
            return token
        else:
            print(f"❌ Login failed: {response.status_code} - {response.text}")
            return None
    except Exception as e:
        print(f"❌ Login error: {e}")
        return None

def test_auth_me(token: str):
    """Test auth/me endpoint."""
    print("🔍 Testing auth/me endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{API_BASE}/auth/me", headers=headers)
        if response.status_code == 200:
            print("✅ Auth/me endpoint working")
            return True
        else:
            print(f"❌ Auth/me failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Auth/me error: {e}")
        return False

def test_funds_get(token: str):
    """Test funds GET endpoint."""
    print("🔍 Testing funds GET endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{API_BASE}/funds", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Funds GET working - {len(data)} funds found")
            return True
        else:
            print(f"❌ Funds GET failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Funds GET error: {e}")
        return False

def test_funds_post(token: str):
    """Test funds POST endpoint."""
    print("🔍 Testing funds POST endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        fund_data = {
            "name": "Test Fund",
            "description": "Test fund for API testing",
            "target_size": 1000000,
            "currency": "EUR",
            "fund_type": "venture_capital",
            "vintage_year": 2025
        }
        response = requests.post(f"{API_BASE}/funds/", json=fund_data, headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Funds POST working - Fund created with ID: {data.get('id')}")
            return True
        else:
            print(f"❌ Funds POST failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Funds POST error: {e}")
        return False

def test_folders_get(token: str):
    """Test folders GET endpoint."""
    print("🔍 Testing folders GET endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{API_BASE}/folders", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Folders GET working - {len(data)} folders found")
            return True
        else:
            print(f"❌ Folders GET failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Folders GET error: {e}")
        return False

def test_documents_get(token: str):
    """Test documents GET endpoint."""
    print("🔍 Testing documents GET endpoint...")
    try:
        headers = {"Authorization": f"Bearer {token}"}
        response = requests.get(f"{API_BASE}/documents", headers=headers)
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Documents GET working - {len(data)} documents found")
            return True
        else:
            print(f"❌ Documents GET failed: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"❌ Documents GET error: {e}")
        return False

def main():
    """Run all tests."""
    print("🚀 Starting API tests...")
    print(f"📍 Testing API at: {API_BASE}")
    print("=" * 50)
    
    # Test health
    if not test_health():
        print("❌ Health check failed, stopping tests")
        sys.exit(1)
    
    # Test login
    token = test_login()
    if not token:
        print("❌ Login failed, stopping tests")
        sys.exit(1)
    
    # Test authenticated endpoints
    tests = [
        test_auth_me,
        test_funds_get,
        test_funds_post,
        test_folders_get,
        test_documents_get
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test(token):
            passed += 1
        print()
    
    print("=" * 50)
    print(f"📊 Test Results: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 All tests passed! API is working correctly.")
        sys.exit(0)
    else:
        print("❌ Some tests failed. Check the output above.")
        sys.exit(1)

if __name__ == "__main__":
    main()

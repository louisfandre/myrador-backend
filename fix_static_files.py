#!/usr/bin/env python3
"""
Script to fix static files structure on Heroku.
"""
import os
import shutil

def fix_static_files():
    """Fix static files structure by moving nested static content to root."""
    static_dir = "static"
    
    if not os.path.exists(static_dir):
        print("❌ Static directory not found!")
        return False
    
    # Check if there's a nested static directory
    nested_static = os.path.join(static_dir, "static")
    if os.path.exists(nested_static):
        print("🔧 Found nested static directory, fixing...")
        
        # Move all files from nested static to root static
        for item in os.listdir(nested_static):
            src = os.path.join(nested_static, item)
            dst = os.path.join(static_dir, item)
            
            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.move(src, dst)
            else:
                if os.path.exists(dst):
                    os.remove(dst)
                shutil.move(src, dst)
        
        # Remove empty nested static directory
        os.rmdir(nested_static)
        print("✅ Fixed static files structure!")
    else:
        print("✅ Static files structure is already correct!")
    
    # List final structure
    print("\n📁 Final static directory structure:")
    for root, dirs, files in os.walk(static_dir):
        level = root.replace(static_dir, '').count(os.sep)
        indent = ' ' * 2 * level
        print(f"{indent}{os.path.basename(root)}/")
        subindent = ' ' * 2 * (level + 1)
        for file in files:
            print(f"{subindent}{file}")
    
    return True

if __name__ == "__main__":
    print("🚀 Fixing static files structure...")
    success = fix_static_files()
    if success:
        print("✅ Static files fixed successfully!")
    else:
        print("❌ Failed to fix static files!")

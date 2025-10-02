#!/usr/bin/env python3
"""
Script pour exécuter les migrations de base de données.
"""
import os
import sys
import subprocess
from pathlib import Path

# Ajouter le répertoire backend au path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

def run_migration():
    """Exécute la migration de la base de données."""
    try:
        print("🔄 Exécution de la migration de la base de données...")
        
        # Changer vers le répertoire backend
        os.chdir(backend_dir)
        
        # Exécuter la migration
        result = subprocess.run([
            "alembic", "upgrade", "head"
        ], capture_output=True, text=True)
        
        if result.returncode == 0:
            print("✅ Migration exécutée avec succès!")
            print(result.stdout)
        else:
            print("❌ Erreur lors de la migration:")
            print(result.stderr)
            return False
            
        return True
        
    except Exception as e:
        print(f"❌ Erreur: {e}")
        return False

if __name__ == "__main__":
    success = run_migration()
    sys.exit(0 if success else 1)

#!/usr/bin/env python3
"""
Script pour créer les nouvelles tables de sauvegarde des analyses et questions.
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.core.database import engine, Base
from app.models.folder_analysis import FolderAnalysis
from app.models.document_question import DocumentQuestion

def create_new_tables():
    """Crée les nouvelles tables pour les analyses et questions."""
    print("🔄 Création des nouvelles tables...")
    
    try:
        # Créer les nouvelles tables
        FolderAnalysis.__table__.create(engine, checkfirst=True)
        DocumentQuestion.__table__.create(engine, checkfirst=True)
        
        print("✅ Tables créées avec succès !")
        print("   - folder_analyses")
        print("   - document_questions")
        
    except Exception as e:
        print(f"❌ Erreur lors de la création des tables: {e}")
        return False
    
    return True

if __name__ == "__main__":
    success = create_new_tables()
    if success:
        print("\n🎉 Migration terminée avec succès !")
    else:
        print("\n💥 Échec de la migration.")
        sys.exit(1)

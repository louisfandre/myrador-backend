#!/usr/bin/env python3
"""
Script pour ajouter les colonnes manquantes au modèle Agent
"""
import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from app.core.config import settings

# Configuration de la base de données
DATABASE_URL = settings.DATABASE_URL
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def add_agent_columns():
    """Ajoute les colonnes manquantes au modèle Agent."""
    try:
        with engine.connect() as conn:
            # Vérifier si les colonnes existent déjà
            result = conn.execute(text("PRAGMA table_info(agents)"))
            columns = [row[1] for row in result.fetchall()]
            
            # Ajouter les colonnes manquantes
            if 'tools' not in columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN tools JSON DEFAULT '[]'"))
                print("✅ Colonne 'tools' ajoutée")
            
            if 'instructions' not in columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN instructions TEXT"))
                print("✅ Colonne 'instructions' ajoutée")
                
            if 'is_active' not in columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN is_active BOOLEAN DEFAULT 1"))
                print("✅ Colonne 'is_active' ajoutée")
            conn.commit()
            print("✅ Colonnes ajoutées avec succès")
            
    except Exception as e:
        print(f"❌ Erreur lors de l'ajout des colonnes: {e}")

if __name__ == "__main__":
    add_agent_columns()

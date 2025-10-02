#!/usr/bin/env python3
"""
Script pour migrer la base de données de production Heroku
"""
import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Configuration de la base de données de production
DATABASE_URL = os.getenv('DATABASE_URL')
if not DATABASE_URL:
    print("❌ DATABASE_URL not found in environment variables")
    sys.exit(1)

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def migrate_production_db():
    """Migre la base de données de production."""
    try:
        with engine.connect() as conn:
            # Vérifier si les colonnes existent déjà
            result = conn.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'agents' 
                AND column_name IN ('tools', 'instructions', 'is_active')
            """))
            existing_columns = [row[0] for row in result.fetchall()]
            
            print(f"Colonnes existantes: {existing_columns}")
            
            # Ajouter les colonnes manquantes
            if 'tools' not in existing_columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN tools JSON DEFAULT '[]'::json"))
                print("✅ Colonne 'tools' ajoutée")
            
            if 'instructions' not in existing_columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN instructions TEXT"))
                print("✅ Colonne 'instructions' ajoutée")
                
            if 'is_active' not in existing_columns:
                conn.execute(text("ALTER TABLE agents ADD COLUMN is_active BOOLEAN DEFAULT true"))
                print("✅ Colonne 'is_active' ajoutée")
            
            conn.commit()
            print("✅ Migration terminée avec succès")
            
    except Exception as e:
        print(f"❌ Erreur lors de la migration: {e}")

if __name__ == "__main__":
    migrate_production_db()

#!/usr/bin/env python3
"""
Script pour migrer les anciens documents S3 vers la nouvelle structure organisée.
Structure: documents/{organization_id}/{folder_id}/{file}
"""

import boto3
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.models.document import Document
from app.models.folder import Folder

# Load environment variables
load_dotenv()

# Database setup
DATABASE_URL = "sqlite:///./myrador.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# S3 setup
s3_client = boto3.client(
    's3',
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION', 'eu-west-3')
)
bucket_name = os.getenv('S3_BUCKET_NAME')

def migrate_documents():
    """Migre les documents vers la nouvelle structure S3."""
    db = SessionLocal()
    
    try:
        # Récupérer tous les documents avec leur dossier
        documents = db.query(Document).join(Folder).all()
        
        print(f"Migration de {len(documents)} documents...")
        
        for doc in documents:
            if doc.file_path and doc.file_path.startswith('documents/') and not doc.file_path.startswith('documents/' + str(doc.folder.fund.organization_id) + '/'):
                # Document à migrer
                old_key = doc.file_path
                
                # Nouvelle clé avec organisation
                organization_id = doc.folder.fund.organization_id
                folder_id = doc.folder_id
                filename = os.path.basename(old_key)
                new_key = f"documents/{organization_id}/{folder_id}/{filename}"
                
                print(f"Migration: {old_key} -> {new_key}")
                
                try:
                    # Copier le fichier vers la nouvelle structure
                    copy_source = {'Bucket': bucket_name, 'Key': old_key}
                    s3_client.copy_object(
                        CopySource=copy_source,
                        Bucket=bucket_name,
                        Key=new_key
                    )
                    
                    # Mettre à jour la base de données
                    doc.file_path = new_key
                    db.commit()
                    
                    # Supprimer l'ancien fichier
                    s3_client.delete_object(Bucket=bucket_name, Key=old_key)
                    
                    print(f"  ✅ Migré avec succès")
                    
                except Exception as e:
                    print(f"  ❌ Erreur: {e}")
                    db.rollback()
            else:
                print(f"  ⏭️  Déjà migré ou local: {doc.file_path}")
        
        print("Migration terminée !")
        
    except Exception as e:
        print(f"Erreur générale: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    migrate_documents()

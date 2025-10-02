"""
Endpoint pour uploader les documents existants vers les vector stores des agents.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Agent, Document, Folder
from app.services.openai_agents_service import openai_agents_service
from app.services.s3_service import S3Service
import os
import tempfile

router = APIRouter()

@router.post("/upload-documents-to-agents/{folder_id}")
async def upload_documents_to_agents(folder_id: int, db: Session = Depends(get_db)):
    """Upload tous les documents d'un dossier vers les vector stores des agents."""
    try:
        # Récupérer le dossier et ses documents
        folder = db.query(Folder).filter(Folder.id == folder_id).first()
        if not folder:
            raise HTTPException(status_code=404, detail="Dossier non trouvé")
        
        documents = db.query(Document).filter(Document.folder_id == folder_id).all()
        if not documents:
            return {"message": "Aucun document trouvé dans ce dossier", "uploaded": 0}
        
        # Récupérer les agents du dossier
        agents = db.query(Agent).filter(Agent.folder_id == folder_id).all()
        if not agents:
            return {"message": "Aucun agent trouvé pour ce dossier", "uploaded": 0}
        
        uploaded_count = 0
        s3_service = S3Service()
        
        for document in documents:
            try:
                # Télécharger le document depuis S3
                s3_key = document.s3_key
                if not s3_key:
                    print(f"⚠️  Document {document.id} n'a pas de clé S3")
                    continue
                
                # Créer un fichier temporaire
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{document.file_type}") as temp_file:
                    # Télécharger depuis S3
                    file_content = await s3_service.download_file(s3_key)
                    temp_file.write(file_content)
                    temp_file_path = temp_file.name
                
                # Upload vers chaque agent du dossier
                for agent in agents:
                    if agent.openai_vector_store_id and not agent.openai_vector_store_id.startswith("vs_temp_"):
                        try:
                            file_id = await openai_agents_service.upload_document_to_vector_store(
                                temp_file_path,
                                document.file_type,
                                agent.openai_vector_store_id
                            )
                            print(f"✅ Document {document.original_filename} uploadé vers agent {agent.name}")
                            uploaded_count += 1
                        except Exception as e:
                            print(f"❌ Erreur upload vers agent {agent.name}: {e}")
                
                # Supprimer le fichier temporaire
                os.unlink(temp_file_path)
                
            except Exception as e:
                print(f"❌ Erreur traitement document {document.id}: {e}")
                continue
        
        return {
            "message": "Documents uploadés vers les agents",
            "uploaded": uploaded_count,
            "documents_count": len(documents),
            "agents_count": len(agents)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de l'upload des documents: {str(e)}"
        )

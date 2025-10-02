"""
Endpoint pour mettre à jour les agents existants avec de vrais IDs OpenAI.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Agent
from app.services.openai_agents_service import openai_agents_service

router = APIRouter()

@router.post("/update-openai-ids")
async def update_agents_openai_ids(db: Session = Depends(get_db)):
    """Met à jour les agents existants avec de vrais IDs OpenAI."""
    try:
        # Récupérer tous les agents
        agents = db.query(Agent).all()
        
        if not agents:
            return {"message": "Aucun agent trouvé", "updated": 0}
        
        updated_count = 0
        
        for agent in agents:
            print(f"Mise à jour de l'agent: {agent.name} (type: {agent.agent_type})")
            
            try:
                # Créer un vrai vector store
                vector_store_id = await openai_agents_service.create_folder_vector_store(
                    agent.folder_id, 
                    1  # organization_id
                )
                
                # Créer un vrai assistant
                agent_config = {
                    'name': agent.name,
                    'agent_type': agent.agent_type,
                    'model': agent.model or 'gpt-4o',
                    'temperature': agent.temperature or 0.1,
                    'max_tokens': agent.max_tokens or 4000,
                    'tools': agent.tools or {'file_search': {'enabled': True}},
                    'instructions': agent.instructions
                }
                
                assistant_id = await openai_agents_service.create_agent_assistant(
                    agent_config, 
                    vector_store_id
                )
                
                # Mettre à jour l'agent avec les vrais IDs
                agent.openai_assistant_id = assistant_id
                agent.openai_vector_store_id = vector_store_id
                
                updated_count += 1
                print(f"  - Assistant créé: {assistant_id}")
                print(f"  - Vector store créé: {vector_store_id}")
                
            except Exception as e:
                print(f"  - Erreur pour l'agent {agent.name}: {e}")
                continue
        
        # Sauvegarder les changements
        db.commit()
        
        return {
            "message": "Agents mis à jour avec de vrais IDs OpenAI",
            "updated": updated_count,
            "agents": [
                {
                    "id": agent.id,
                    "name": agent.name,
                    "agent_type": agent.agent_type,
                    "openai_assistant_id": agent.openai_assistant_id,
                    "openai_vector_store_id": agent.openai_vector_store_id
                }
                for agent in agents
            ]
        }
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Erreur lors de la mise à jour des agents: {str(e)}"
        )

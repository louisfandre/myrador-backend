"""
API routes for advanced agent management
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import json

from app.core.database import get_db
from app.models.agent import Agent
from app.models.folder import Folder
from app.models.fund import Fund
from app.models.organization import Organization
from app.utils.dependencies import get_current_organization
from app.services.openai_agents_service import openai_agents_service
from app.schemas.agent import AgentResponse, AgentCreate, AgentUpdate

router = APIRouter(prefix="/agents", tags=["agent-management"])

@router.post("/", response_model=AgentResponse)
async def create_agent(
    agent_data: dict,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Crée un nouvel agent avec configuration personnalisée."""
    try:
        # Vérifier que le dossier appartient à l'organisation
        folder = db.query(Folder).join(Fund).filter(
            Folder.id == agent_data.get('folder_id'),
            Fund.organization_id == current_organization.id
        ).first()
        
        if not folder:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Dossier non trouvé"
            )
        
        # Créer le vector store pour ce dossier
        vector_store_id = await openai_agents_service.create_folder_vector_store(
            agent_data.get('folder_id'), 
            current_organization.id
        )
        
        # Créer l'assistant OpenAI
        assistant_id = await openai_agents_service.create_agent_assistant(
            agent_data, 
            vector_store_id
        )
        
        # Créer l'agent en base
        agent = Agent(
            name=agent_data.get('name'),
            agent_type=agent_data.get('agent_type'),
            openai_assistant_id=assistant_id,
            openai_vector_store_id=vector_store_id,
            folder_id=agent_data.get('folder_id'),
            status="ACTIVE",
            model=agent_data.get('model', 'gpt-4o'),
            temperature=str(agent_data.get('temperature', 0.1)),
            max_tokens=agent_data.get('max_tokens', 4000)
        )
        
        db.add(agent)
        db.commit()
        db.refresh(agent)
        
        return AgentResponse(
            id=agent.id,
            name=agent.name,
            agent_type=agent.agent_type,
            status=agent.status,
            openai_assistant_id=agent.openai_assistant_id,
            openai_vector_store_id=agent.openai_vector_store_id,
            model=agent.model,
            temperature=agent.temperature,
            max_tokens=agent.max_tokens,
            folder_id=agent.folder_id,
            created_at=agent.created_at,
            updated_at=agent.updated_at
        )
        
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors de la création de l'agent: {str(e)}"
        )

@router.get("/", response_model=List[AgentResponse])
async def get_agents(
    folder_id: int = None,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère tous les agents d'une organisation ou d'un dossier."""
    query = db.query(Agent).join(Folder).join(Fund).filter(
        Fund.organization_id == current_organization.id
    )
    
    if folder_id:
        query = query.filter(Agent.folder_id == folder_id)
    
    agents = query.all()
    
    return [
        AgentResponse(
            id=agent.id,
            name=agent.name,
            agent_type=agent.agent_type,
            status=agent.status,
            openai_assistant_id=agent.openai_assistant_id,
            openai_vector_store_id=agent.openai_vector_store_id,
            model=agent.model,
            temperature=agent.temperature,
            max_tokens=agent.max_tokens,
            folder_id=agent.folder_id,
            created_at=agent.created_at,
            updated_at=agent.updated_at
        )
        for agent in agents
    ]

@router.get("/{agent_id}", response_model=AgentResponse)
async def get_agent(
    agent_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère un agent spécifique."""
    agent = db.query(Agent).join(Folder).join(Fund).filter(
        Agent.id == agent_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent non trouvé"
        )
    
    return AgentResponse(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        status=agent.status,
        openai_assistant_id=agent.openai_assistant_id,
        openai_vector_store_id=agent.openai_vector_store_id,
        model=agent.model,
        temperature=agent.temperature,
        max_tokens=agent.max_tokens,
        folder_id=agent.folder_id,
        created_at=agent.created_at,
        updated_at=agent.updated_at
    )

@router.put("/{agent_id}", response_model=AgentResponse)
async def update_agent(
    agent_id: int,
    agent_data: dict,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Met à jour un agent existant."""
    agent = db.query(Agent).join(Folder).join(Fund).filter(
        Agent.id == agent_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent non trouvé"
        )
    
    # Mettre à jour les champs
    for field, value in agent_data.items():
        if hasattr(agent, field):
            setattr(agent, field, value)
    
    db.commit()
    db.refresh(agent)
    
    return AgentResponse(
        id=agent.id,
        name=agent.name,
        agent_type=agent.agent_type,
        status=agent.status,
        openai_assistant_id=agent.openai_assistant_id,
        openai_vector_store_id=agent.openai_vector_store_id,
        model=agent.model,
        temperature=agent.temperature,
        max_tokens=agent.max_tokens,
        folder_id=agent.folder_id,
        created_at=agent.created_at,
        updated_at=agent.updated_at
    )

@router.patch("/{agent_id}")
async def toggle_agent_status(
    agent_id: int,
    status_data: dict,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Active/désactive un agent."""
    agent = db.query(Agent).join(Folder).join(Fund).filter(
        Agent.id == agent_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent non trouvé"
        )
    
    agent.status = "ACTIVE" if status_data.get('is_active', True) else "INACTIVE"
    db.commit()
    
    return {"message": f"Agent {'activé' if agent.status == 'ACTIVE' else 'désactivé'} avec succès"}

@router.delete("/{agent_id}")
async def delete_agent(
    agent_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Supprime un agent."""
    agent = db.query(Agent).join(Folder).join(Fund).filter(
        Agent.id == agent_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent non trouvé"
        )
    
    db.delete(agent)
    db.commit()
    
    return {"message": "Agent supprimé avec succès"}

@router.post("/test")
async def test_agent(
    agent_config: dict,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Teste une configuration d'agent sans la sauvegarder."""
    try:
        # Créer un vector store temporaire pour le test
        vector_store_id = await openai_agents_service.create_folder_vector_store(
            agent_config.get('folder_id'), 
            current_organization.id
        )
        
        # Créer l'assistant temporaire
        assistant_id = await openai_agents_service.create_agent_assistant(
            agent_config, 
            vector_store_id
        )
        
        # Test simple
        test_result = await openai_agents_service.run_agent_analysis(
            agent_config.get('agent_type', 'custom'),
            assistant_id,
            "Test de configuration",
            "Ceci est un test de l'agent"
        )
        
        return {
            "message": "Test réussi",
            "assistant_id": assistant_id,
            "vector_store_id": vector_store_id,
            "test_result": test_result
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erreur lors du test: {str(e)}"
        )

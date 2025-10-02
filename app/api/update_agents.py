"""
Endpoint pour mettre à jour les instructions des agents existants.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models import Agent
from app.services.openai_agents_service import openai_agents_service

router = APIRouter()

@router.post("/update-instructions")
async def update_agents_instructions(db: Session = Depends(get_db)):
    """Met à jour les instructions de tous les agents existants."""
    try:
        # Récupérer tous les agents
        agents = db.query(Agent).all()
        
        if not agents:
            return {"message": "Aucun agent trouvé", "updated": 0}
        
        updated_count = 0
        
        for agent in agents:
            print(f"Mise à jour de l'agent: {agent.name} (type: {agent.agent_type})")
            
            # Récupérer les vraies instructions
            instructions = openai_agents_service._get_agent_instructions(agent.agent_type)
            agent.instructions = instructions
            
            # Mettre à jour les outils par défaut
            if agent.agent_type in ['market_analyst', 'valuation_analyst', 'financial_analyst']:
                agent.tools = {
                    'file_search': {'enabled': True},
                    'web_search': {'enabled': False},
                    'code_interpreter': {'enabled': False}
                }
            
            updated_count += 1
            print(f"  - Instructions mises à jour ({len(instructions)} caractères)")
        
        # Sauvegarder les changements
        db.commit()
        
        return {
            "message": "Agents mis à jour avec succès",
            "updated": updated_count,
            "agents": [
                {
                    "id": agent.id,
                    "name": agent.name,
                    "agent_type": agent.agent_type,
                    "instructions_length": len(agent.instructions) if agent.instructions else 0,
                    "tools": agent.tools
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

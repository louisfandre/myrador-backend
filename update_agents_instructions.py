#!/usr/bin/env python3
"""
Script pour mettre à jour les instructions des agents existants avec les vraies instructions spécialisées.
"""
import os
import sys
import asyncio
from pathlib import Path

# Add the backend directory to the Python path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.database import get_db
from app.models import Agent
from app.services.openai_agents_service import openai_agents_service
from sqlalchemy.orm import Session

def update_agents_instructions():
    """Met à jour les instructions de tous les agents existants."""
    db = next(get_db())
    
    try:
        # Récupérer tous les agents
        agents = db.query(Agent).all()
        print(f"Trouvé {len(agents)} agents à mettre à jour")
        
        for agent in agents:
            print(f"Mise à jour de l'agent: {agent.name} (type: {agent.agent_type})")
            
            # Récupérer les vraies instructions
            instructions = openai_agents_service._get_agent_instructions(agent.agent_type)
            
            # Mettre à jour l'agent
            agent.instructions = instructions
            
            # Mettre à jour les outils par défaut
            if agent.agent_type in ['market_analyst', 'valuation_analyst', 'financial_analyst']:
                agent.tools = {
                    'file_search': {'enabled': True},
                    'web_search': {'enabled': False},
                    'code_interpreter': {'enabled': False}
                }
            
            print(f"  - Instructions mises à jour ({len(instructions)} caractères)")
            print(f"  - Outils configurés: {agent.tools}")
        
        # Sauvegarder les changements
        db.commit()
        print("✅ Tous les agents ont été mis à jour avec succès !")
        
    except Exception as e:
        print(f"❌ Erreur lors de la mise à jour: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    update_agents_instructions()

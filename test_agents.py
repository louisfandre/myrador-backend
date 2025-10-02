#!/usr/bin/env python3
"""
Script de test pour les agents d'analyse IA.
"""
import os
import sys
import asyncio
from pathlib import Path

# Ajouter le répertoire backend au path
backend_dir = Path(__file__).parent
sys.path.insert(0, str(backend_dir))

from app.core.database import get_db
from app.models.agent import Agent, AgentAnalysis, AgentType
from app.models.folder import Folder
from app.services.openai_agents_service import openai_agents_service

async def test_agents():
    """Test des agents d'analyse."""
    try:
        print("🧪 Test des agents d'analyse IA...")
        
        # Vérifier la configuration OpenAI
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key:
            print("❌ OPENAI_API_KEY non configuré")
            return False
        
        print("✅ Configuration OpenAI trouvée")
        
        # Test de création d'un Vector Store
        print("🔄 Test de création d'un Vector Store...")
        vector_store_id = await openai_agents_service.create_folder_vector_store(1, 1)
        print(f"✅ Vector Store créé: {vector_store_id}")
        
        # Test de création d'un assistant
        print("🔄 Test de création d'un assistant...")
        assistant_id = await openai_agents_service.create_agent_assistant(
            'market_analyst', 
            vector_store_id
        )
        print(f"✅ Assistant créé: {assistant_id}")
        
        # Test d'analyse (simulation)
        print("🔄 Test d'analyse...")
        result = await openai_agents_service.run_agent_analysis(
            'market_analyst',
            assistant_id,
            "Test context",
            "Test inputs"
        )
        print(f"✅ Analyse terminée: {result['status']}")
        
        return True
        
    except Exception as e:
        print(f"❌ Erreur lors du test: {e}")
        import traceback
        traceback.print_exc()
        return False

async def main():
    """Fonction principale."""
    success = await test_agents()
    if success:
        print("\n🎉 Tous les tests sont passés!")
    else:
        print("\n💥 Certains tests ont échoué!")
    return success

if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)

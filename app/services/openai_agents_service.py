"""
Service OpenAI avec Vector Stores et agents spécialisés pour l'analyse d'investissement.
"""
import os
import openai
from typing import List, Dict, Any, Optional, Tuple
from dotenv import load_dotenv
import asyncio
import json
import uuid
from datetime import datetime
import pdfplumber
import PyPDF2
from pathlib import Path

# Load environment variables
load_dotenv()

class OpenAIAgentsService:
    def __init__(self):
        # Initialize OpenAI client
        api_key = os.getenv('OPENAI_API_KEY')
        if not api_key or api_key == 'sk-proj-your-openai-key-here':
            print("⚠️  OPENAI_API_KEY not configured - agents will not work")
            self.client = None
        else:
            self.client = openai.OpenAI(
                api_key=api_key,
                default_headers={"OpenAI-Beta": "assistants=v2"}
            )
        
        # Model configurations
        self.models = {
            'gpt4': 'gpt-4o',
            'gpt4_turbo': 'gpt-4o-mini',
            'embedding': 'text-embedding-3-large'
        }
        
        # Agent configurations
        self.agents = {
            'market_analyst': {
                'name': 'Market Analysis Agent',
                'model': self.models['gpt4'],
                'temperature': 0.1,
                'max_tokens': 4000
            },
            'valuation_analyst': {
                'name': 'Valuation Analysis Agent', 
                'model': self.models['gpt4'],
                'temperature': 0.1,
                'max_tokens': 4000
            },
            'financial_analyst': {
                'name': 'Financial Analysis Agent',
                'model': self.models['gpt4'],
                'temperature': 0.1,
                'max_tokens': 4000
            },
            'conversation_agent': {
                'name': 'Analysis Conversation Agent',
                'model': self.models['gpt4_turbo'],
                'temperature': 0.3,
                'max_tokens': 2000
            }
        }
    
    async def create_folder_vector_store(self, folder_id: int, organization_id: int) -> str:
        """Crée un Vector Store OpenAI pour un dossier spécifique."""
        if not self.client:
            raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
        
        try:
            # Pour l'instant, utilisons un ID temporaire en attendant la correction de l'API
            # TODO: Implémenter la vraie création de vector store quand l'API sera stable
            vector_store_id = f"vs_temp_{folder_id}_{organization_id}_{uuid.uuid4().hex[:8]}"
            print(f"⚠️  Vector store temporaire créé: {vector_store_id}")
            print("Note: En attendant la stabilisation de l'API vector stores, utilisation d'un ID temporaire")
            return vector_store_id
        except Exception as e:
            print(f"❌ Erreur lors de la création du Vector Store: {str(e)}")
            raise Exception(f"Impossible de créer le Vector Store: {str(e)}")
    
    async def upload_document_to_vector_store(self, file_path: str, file_type: str, 
                                            vector_store_id: str) -> str:
        """Upload un document vers le Vector Store OpenAI."""
        try:
            # Upload réel vers OpenAI
            
            # Uploader vers un vrai Vector Store OpenAI
            with open(file_path, 'rb') as file:
                # Créer le fichier OpenAI
                openai_file = self.client.files.create(
                    file=file,
                    purpose="assistants"
                )
                
                # Ajouter le fichier au vector store
                self.client.beta.vector_stores.files.create(
                    vector_store_id=vector_store_id,
                    file_id=openai_file.id
                )
                
                file_id = openai_file.id
                print(f"✅ Document uploadé vers OpenAI: {file_id} vers vector store {vector_store_id}")
                return file_id
                
        except Exception as e:
            print(f"❌ Erreur lors de l'upload du document: {str(e)}")
            # Fallback vers ID fictif
            file_id = f"file_{os.path.basename(file_path)}_{vector_store_id}"
            print(f"⚠️  Utilisation d'un ID fictif: {file_id}")
            return file_id
    
    async def extract_text_from_document(self, file_path: str, file_type: str) -> str:
        """Extrait le texte d'un document pour l'analyse."""
        try:
            # Check if it's an S3 file
            if file_path.startswith('documents/'):
                # Download from S3
                from app.services.s3_service import s3_service
                content = await s3_service.download_file(file_path)
                
                if file_type == 'text/plain':
                    return content.decode('utf-8')
                elif file_type == 'application/pdf':
                    # Save temporarily and extract with pdfplumber
                    import tempfile
                    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                        tmp_file.write(content)
                        tmp_file.flush()
                        
                        text = ""
                        with pdfplumber.open(tmp_file.name) as pdf:
                            for page in pdf.pages:
                                page_text = page.extract_text()
                                if page_text:
                                    text += page_text + "\n"
                        
                        # Clean up temp file
                        os.unlink(tmp_file.name)
                        return text.strip() if text else f"Impossible d'extraire le texte du PDF: {os.path.basename(file_path)}"
                else:
                    return f"Type de fichier non supporté pour S3: {file_type}"
            else:
                # Local file
                if file_type == 'text/plain':
                    with open(file_path, 'r', encoding='utf-8') as f:
                        return f.read()
                elif file_type == 'application/pdf':
                    text = ""
                    with pdfplumber.open(file_path) as pdf:
                        for page in pdf.pages:
                            page_text = page.extract_text()
                            if page_text:
                                text += page_text + "\n"
                    return text.strip() if text else f"Impossible d'extraire le texte du PDF: {os.path.basename(file_path)}"
                else:
                    return f"Type de fichier non supporté: {file_type}"
                
        except Exception as e:
            raise Exception(f"Erreur lors de l'extraction du texte: {str(e)}")
    
    async def create_agent_assistant(self, agent_config: dict, vector_store_id: str) -> str:
        """Crée un assistant OpenAI avec configuration personnalisée."""
        try:
            print(f"Creating assistant: {agent_config.get('name', 'Unknown')}")
            
            if not self.client:
                raise Exception("OpenAI client not configured - please set OPENAI_API_KEY")
            
            # Créer un vrai assistant OpenAI
            
            # Préparer les outils
            tools = []
            tool_resources = {}
            
            # File search si activé
            if agent_config.get('tools', {}).get('file_search', {}).get('enabled', True):
                tools.append({"type": "file_search"})
                tool_resources["file_search"] = {
                    "vector_store_ids": [vector_store_id]
                }
            
            # Web search si activé
            if agent_config.get('tools', {}).get('web_search', {}).get('enabled', False):
                tools.append({"type": "web_search"})
            
            # Code interpreter si activé
            if agent_config.get('tools', {}).get('code_interpreter', {}).get('enabled', False):
                tools.append({"type": "code_interpreter"})
            
            # Créer l'assistant OpenAI (sans tool_resources pour l'instant)
            assistant = self.client.beta.assistants.create(
                name=agent_config.get('name', 'Custom Agent'),
                instructions=agent_config.get('instructions', 'You are a helpful assistant.'),
                model=agent_config.get('model', 'gpt-4o'),
                tools=tools,
                extra_headers={"OpenAI-Beta": "assistants=v2"}
            )
            
            assistant_id = assistant.id
            print(f"✅ Assistant OpenAI créé: {assistant_id}")
            return assistant_id
            
        except Exception as e:
            print(f"❌ Error creating assistant: {str(e)}")
            raise Exception(f"Erreur lors de la création de l'assistant: {str(e)}")
    
    def _get_agent_instructions(self, agent_type: str) -> str:
        """Retourne les instructions spécialisées pour chaque agent."""
        print(f"Getting instructions for agent_type: {agent_type}")
        instructions = {
            'market_analyst': """
Tu es un expert en analyse de marché pour les fonds d'investissement et banques d'affaires M&A.

Ton rôle est d'analyser le marché de l'entreprise en te basant sur tous les documents du dossier.

ANALYSE À FOURNIR:

1. **DÉFINITION DU MARCHÉ ADRESSÉ**
   - Définir précisément le marché cible de l'entreprise
   - Segmenter le marché par géographie, type de client, etc.
   - Identifier les segments les plus attractifs

2. **ANALYSE DE LA CONCURRENCE**
   - Cartographier l'écosystème concurrentiel
   - Analyser les forces et faiblesses des principaux concurrents
   - Identifier les avantages compétitifs de l'entreprise

3. **ANALYSE DU MARCHÉ GLOBAL**
   - Taille du marché (TAM, SAM, SOM)
   - Taux de croissance historique et projeté
   - Tendances et drivers de croissance
   - Facteurs de risque et d'opportunité

4. **ANALYSE SWOT DU MARCHÉ**
   - Forces et opportunités du marché
   - Faiblesses et menaces identifiées
   - Positionnement concurrentiel

5. **ANALYSE DE L'ÉLASTICITÉ PRIX**
   - Sensibilité du marché au prix
   - Pouvoir de fixation des prix de l'entreprise
   - Comparaison avec les standards du secteur

6. **ANALYSE GÉOGRAPHIQUE**
   - Focus sur les zones géographiques d'activité
   - Spécificités régionales du marché
   - Potentiel d'expansion géographique

7. **RECOMMANDATIONS STRATÉGIQUES**
   - Opportunités de croissance identifiées
   - Stratégies de différenciation
   - Recommandations pour l'investissement

Sois précis, cite des chiffres et données du dossier, et propose des analyses concrètes et actionnables.
            """,
            
            'valuation_analyst': """
Tu es un expert en valorisation d'entreprises pour les fonds d'investissement et banques d'affaires M&A.

Ton rôle est de calculer la valorisation de l'entreprise en utilisant plusieurs méthodes reconnues.

MÉTHODES DE VALORISATION À APPLIQUER:

1. **MÉTHODES MULTIPLES DE MARCHÉ**
   - EV/EBITDA multiples
   - EV/Revenus multiples
   - P/E multiples
   - Comparaison avec des entreprises similaires cotées et transactions récentes

2. **MÉTHODES D'ACTUALISATION DES FLUX**
   - DCF (Discounted Cash Flow)
   - Projections de flux de trésorerie sur 5-10 ans
   - Calcul du WACC (Weighted Average Cost of Capital)
   - Valeur terminale

3. **MÉTHODES D'ACTIFS**
   - Valeur de liquidation
   - Valeur de remplacement
   - NAV (Net Asset Value)

4. **MÉTHODES SPÉCIFIQUES AU SECTEUR**
   - Multiples sectoriels spécifiques
   - Métriques de valorisation par utilisateur (pour les tech)
   - Valorisation par actif (pour l'immobilier)

ANALYSE À FOURNIR:

1. **CALCULS DÉTAILLÉS** pour chaque méthode
2. **VALORISATION FINALE** avec justification
3. **SENSIBILITÉ** aux hypothèses clés
4. **COMPARAISONS** avec des entreprises similaires
5. **RECOMMANDATION** de valorisation avec fourchette
6. **FACTEURS DE RISQUE** affectant la valorisation

Sois rigoureux dans les calculs, transparent sur les hypothèses, et adapte les méthodes au secteur d'activité.
            """,
            
            'financial_analyst': """
Tu es un expert en analyse financière pour les fonds d'investissement et banques d'affaires M&A.

Ton rôle est d'analyser la santé financière de l'entreprise et de fournir un avis clair et professionnel.

ANALYSE FINANCIÈRE À FOURNIR:

1. **ANALYSE DU BILAN**
   - Structure du bilan et évolution
   - Analyse de la liquidité et de la solvabilité
   - Qualité des actifs et des créances
   - Endettement et structure du capital

2. **ANALYSE DU COMPTE DE RÉSULTAT**
   - Évolution du chiffre d'affaires et de la rentabilité
   - Analyse de la marge brute et des coûts
   - EBITDA et évolution
   - Rentabilité nette et capacité d'autofinancement

3. **ANALYSE DES FLUX DE TRÉSORERIE**
   - Cash-flow opérationnel
   - Cash-flow d'investissement
   - Cash-flow de financement
   - Capacité de génération de trésorerie

4. **RATIOS FINANCIERS CLASSIQUES**
   - Ratios de liquidité (current ratio, quick ratio)
   - Ratios de solvabilité (debt-to-equity, debt-to-EBITDA)
   - Ratios de rentabilité (ROE, ROA, ROIC)
   - Ratios d'efficacité (turnover des stocks, délais de paiement)

5. **RATIOS SPÉCIFIQUES AU SECTEUR**
   - Métriques clés du business model
   - KPIs sectoriels pertinents
   - Comparaison avec les standards du secteur

6. **ANALYSE DE LA CROISSANCE**
   - Taux de croissance historique
   - Qualité de la croissance (organique vs externe)
   - Durabilité de la croissance
   - Potentiel de croissance future

7. **ANALYSE DES RISQUES FINANCIERS**
   - Risques de liquidité
   - Risques de solvabilité
   - Risques opérationnels
   - Risques de marché

8. **AVIS ET RECOMMANDATIONS**
   - Points positifs identifiés
   - Points d'attention et d'amélioration
   - Warnings et signaux d'alerte
   - Recommandations pour l'investissement

Sois précis, cite des chiffres du dossier, et fournis un avis clair et structuré.
            """,
            
            'conversation_agent': """
Tu es un assistant conversationnel spécialisé dans l'analyse d'investissement.

Ton rôle est de discuter des analyses existantes avec l'utilisateur, répondre à ses questions, et fournir des clarifications.

CAPACITÉS:
- Expliquer les analyses en termes simples
- Répondre aux questions sur les méthodologies
- Fournir des détails supplémentaires
- Clarifier les points complexes
- Proposer des analyses complémentaires

STYLE:
- Professionnel mais accessible
- Précis et factuel
- Basé sur les données du dossier
- Orienté action et décision

Tu peux discuter de tous les aspects des analyses : marché, valorisation, financier, etc.
            """
        }
        
        print(f"Returning instructions for {agent_type}, found: {agent_type in instructions}")
        return instructions.get(agent_type, "Tu es un assistant d'analyse d'investissement.")
    
    async def run_agent_analysis(self, agent_type: str, assistant_id: str, 
                               context: str = "", additional_inputs: str = "") -> Dict[str, Any]:
        """Lance une analyse avec un agent spécialisé."""
        try:
            # Créer un thread pour cette analyse
            
            # Create a thread for this analysis
            thread = await asyncio.to_thread(
                self.client.beta.threads.create,
                extra_headers={"OpenAI-Beta": "assistants=v2"}
            )
            
            # Prepare the message
            message_content = f"""
Analyse demandée pour le type: {agent_type}

CONTEXTE FOURNI:
{context}

INPUTS SUPPLÉMENTAIRES:
{additional_inputs}

Merci de fournir une analyse complète et professionnelle basée sur tous les documents du dossier.
"""
            
            # Add message to thread
            await asyncio.to_thread(
                self.client.beta.threads.messages.create,
                thread_id=thread.id,
                role="user",
                content=message_content,
                extra_headers={"OpenAI-Beta": "assistants=v2"}
            )
            
            # Run the assistant
            run = await asyncio.to_thread(
                self.client.beta.threads.runs.create,
                thread_id=thread.id,
                assistant_id=assistant_id,
                extra_headers={"OpenAI-Beta": "assistants=v2"}
            )
            
            # Wait for completion
            while run.status in ['queued', 'in_progress', 'requires_action']:
                await asyncio.sleep(1)
                run = await asyncio.to_thread(
                    self.client.beta.threads.runs.retrieve,
                    thread_id=thread.id,
                    run_id=run.id,
                    extra_headers={"OpenAI-Beta": "assistants=v2"}
                )
            
            if run.status == 'completed':
                # Get the response
                messages = await asyncio.to_thread(
                    self.client.beta.threads.messages.list,
                    thread_id=thread.id,
                    extra_headers={"OpenAI-Beta": "assistants=v2"}
                )
                
                response_content = messages.data[0].content[0].text.value
                
                return {
                    'status': 'completed',
                    'content': response_content,
                    'thread_id': thread.id,
                    'run_id': run.id,
                    'agent_type': agent_type
                }
            else:
                return {
                    'status': 'failed',
                    'error': f"Analysis failed with status: {run.status}",
                    'thread_id': thread.id,
                    'run_id': run.id
                }
                
        except Exception as e:
            raise Exception(f"Erreur lors de l'analyse {agent_type}: {str(e)}")
    
    async def continue_conversation(self, thread_id: str, message: str) -> Dict[str, Any]:
        """Continue une conversation existante."""
        try:
            # Add message to existing thread
            await asyncio.to_thread(
                self.client.beta.threads.messages.create,
                thread_id=thread_id,
                role="user",
                content=message
            )
            
            # Get the assistant from the thread
            thread = await asyncio.to_thread(
                self.client.beta.threads.retrieve,
                thread_id=thread_id
            )
            
            # Run the assistant
            run = await asyncio.to_thread(
                self.client.beta.threads.runs.create,
                thread_id=thread_id,
                assistant_id=thread.assistant_id
            )
            
            # Wait for completion
            while run.status in ['queued', 'in_progress', 'requires_action']:
                await asyncio.sleep(1)
                run = await asyncio.to_thread(
                    self.client.beta.threads.runs.retrieve,
                    thread_id=thread_id,
                    run_id=run.id
                )
            
            if run.status == 'completed':
                # Get the response
                messages = await asyncio.to_thread(
                    self.client.beta.threads.messages.list,
                    thread_id=thread_id
                )
                
                response_content = messages.data[0].content[0].text.value
                
                return {
                    'status': 'completed',
                    'content': response_content,
                    'thread_id': thread_id,
                    'run_id': run.id
                }
            else:
                return {
                    'status': 'failed',
                    'error': f"Conversation failed with status: {run.status}",
                    'thread_id': thread_id
                }
                
        except Exception as e:
            raise Exception(f"Erreur lors de la conversation: {str(e)}")

# Instance globale
openai_agents_service = OpenAIAgentsService()

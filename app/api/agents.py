"""
API endpoints pour les agents d'analyse IA spécialisés.
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Optional
import asyncio
from app.core.database import get_db
from app.schemas.agent import (
    AgentResponse, AgentCreate, AgentUpdate,
    AgentAnalysisResponse, AgentAnalysisCreate, AgentAnalysisUpdate,
    AgentAnalysisRequest, AgentAnalysisWithConversations,
    AnalysisConversationResponse, AnalysisConversationCreate,
    ConversationMessageResponse, ConversationMessageRequest
)
from app.models.agent import Agent, AgentAnalysis, AnalysisConversation, ConversationMessage, AgentType
from app.models.folder import Folder
from app.models.fund import Fund
from app.services.openai_agents_service import openai_agents_service
from app.utils.dependencies import get_current_user, get_current_organization
from app.models.user import User
from app.models.organization import Organization
import asyncio
import json
import os
import tempfile
import boto3
from datetime import datetime

router = APIRouter(prefix="/agents", tags=["agents"])


def setup_folder_agents(folder_id: int, organization_id: int):
    """Configure les agents pour un dossier."""
    from app.core.database import SessionLocal
    
    db = SessionLocal()
    try:
        print(f"Starting setup_folder_agents for folder_id={folder_id}, organization_id={organization_id}")
        
        # Vérifier si le dossier existe
        folder = db.query(Folder).join(Fund).filter(
            Folder.id == folder_id,
            Fund.organization_id == organization_id
        ).first()
        
        if not folder:
            raise Exception("Dossier non trouvé")
        
        print(f"Folder found: {folder.name}")
        
        # Créer le vector store pour ce dossier
        vector_store_id = asyncio.run(openai_agents_service.create_folder_vector_store(folder_id, organization_id))
        print(f"Vector store créé: {vector_store_id}")
        
        # Uploader les documents existants vers le vector store
        for document in folder.documents:
            try:
                # Télécharger le document depuis S3 vers un fichier temporaire
                import tempfile
                import boto3
                
                s3_client = boto3.client('s3')
                with tempfile.NamedTemporaryFile(delete=False, suffix=f".{document.file_type}") as temp_file:
                    s3_client.download_file(document.s3_bucket, document.s3_key, temp_file.name)
                    
                    # Uploader vers OpenAI
                    file_id = asyncio.run(openai_agents_service.upload_document_to_vector_store(
                        temp_file.name, document.file_type, vector_store_id
                    ))
                    print(f"Document uploadé: {document.name} -> {file_id}")
                    
                    # Nettoyer le fichier temporaire
                    os.unlink(temp_file.name)
                    
            except Exception as e:
                print(f"Erreur upload document {document.name}: {e}")
        
        # Créer les agents spécialisés
        agent_types = [
            ("market_analyst", "Market Analyst"),
            ("valuation_analyst", "Valuation Analyst"), 
            ("financial_analyst", "Financial Analyst")
        ]
        
        created_agents = []
        
        for agent_type_str, agent_name in agent_types:
            print(f"Processing agent_type: {agent_type_str}")
            
            # Configuration de l'agent avec outils par défaut
            agent_config = {
                'name': f"{agent_name} Agent",
                'agent_type': agent_type_str,
                'model': 'gpt-4o',
                'temperature': 0.1,
                'max_tokens': 4000,
                'tools': {
                    'file_search': {'enabled': True},
                    'web_search': {'enabled': False},
                    'code_interpreter': {'enabled': False}
                },
                'instructions': openai_agents_service._get_agent_instructions(agent_type_str)
            }
            
            # Créer l'assistant OpenAI réel
            assistant_id = asyncio.run(openai_agents_service.create_agent_assistant(agent_config, vector_store_id))
            print(f"Assistant créé: {assistant_id}")
            
            # Créer l'agent en base avec les vrais IDs
            agent = Agent(
                name=agent_config['name'],
                agent_type=agent_type_str,
                openai_assistant_id=assistant_id,
                openai_vector_store_id=vector_store_id,
                folder_id=folder_id,
                status="ACTIVE",
                model=agent_config['model'],
                temperature=agent_config['temperature'],
                max_tokens=agent_config['max_tokens'],
                tools=agent_config['tools'],
                instructions=agent_config['instructions'],
                is_active=True
            )
            
            db.add(agent)
            created_agents.append(agent)
            print(f"Agent created: {agent.name}")
        
        db.commit()
        print(f"Successfully created {len(created_agents)} agents")
        
        return created_agents
        
    except Exception as e:
        print(f"Error in setup_folder_agents: {e}")
        import traceback
        traceback.print_exc()
        raise Exception(f"Erreur lors de la configuration des agents: {str(e)}")
    finally:
        db.close()


@router.get("/folders/{folder_id}", response_model=List[AgentResponse])
async def get_folder_agents(
    folder_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère les agents d'un dossier."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        print(f"Folder {folder_id} not found for organization {current_organization.id}")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    print(f"Folder found: {folder.name}")
    agents = db.query(Agent).filter(Agent.folder_id == folder_id).all()
    print(f"Found {len(agents)} agents for folder {folder_id}")
    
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


@router.delete("/folders/{folder_id}/agents")
async def delete_folder_agents(
    folder_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Supprime tous les agents d'un dossier."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    # Supprimer tous les agents du dossier
    agents = db.query(Agent).filter(Agent.folder_id == folder_id).all()
    for agent in agents:
        db.delete(agent)
    
    db.commit()
    
    return {"message": f"{len(agents)} agents supprimés du dossier {folder_id}"}


@router.delete("/analyses/{analysis_id}")
async def delete_agent_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Supprime une analyse d'agent."""
    # Vérifier que l'analyse existe et appartient à l'organisation
    analysis = db.query(AgentAnalysis).join(Agent).join(Folder).join(Fund).filter(
        AgentAnalysis.id == analysis_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analyse non trouvée"
        )
    
    # Supprimer l'analyse (les conversations seront supprimées en cascade)
    db.delete(analysis)
    db.commit()
    
    return {"message": "Analyse supprimée avec succès"}


@router.delete("/folders/{folder_id}/analyses")
async def delete_folder_agent_analyses(
    folder_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Supprime toutes les analyses d'agents d'un dossier."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    # Supprimer toutes les analyses d'agents du dossier
    analyses = db.query(AgentAnalysis).join(Agent).filter(
        Agent.folder_id == folder_id
    ).all()
    
    for analysis in analyses:
        db.delete(analysis)
    
    db.commit()
    
    return {"message": f"{len(analyses)} analyses d'agents supprimées du dossier {folder_id}"}


@router.post("/folders/{folder_id}/setup")
async def setup_folder_agents_endpoint(
    folder_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Configure les agents pour un dossier."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    # Vérifier si les agents existent déjà
    existing_agents = db.query(Agent).filter(Agent.folder_id == folder_id).all()
    if existing_agents:
        print(f"Found {len(existing_agents)} existing agents for folder {folder_id}")
        # Supprimer les agents existants avant de recréer
        for agent in existing_agents:
            db.delete(agent)
        db.commit()
        print(f"Deleted {len(existing_agents)} existing agents")
    
    # Lancer la configuration en arrière-plan
    background_tasks.add_task(
        setup_folder_agents,
        folder_id,
        current_organization.id
    )
    
    return {"message": "Configuration des agents lancée en arrière-plan"}


@router.post("/folders/{folder_id}/analyses", response_model=AgentAnalysisResponse)
async def create_agent_analysis(
    folder_id: int,
    analysis_request: AgentAnalysisRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Crée une nouvelle analyse avec un agent spécialisé."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    # Trouver l'agent correspondant
    agent = db.query(Agent).filter(
        Agent.folder_id == folder_id,
        Agent.agent_type == analysis_request.agent_type
    ).first()
    
    if not agent:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Agent {analysis_request.agent_type} non trouvé pour ce dossier"
        )
    
    # Créer l'analyse en base
    analysis = AgentAnalysis(
        title=analysis_request.title,
        agent_type=analysis_request.agent_type,
        content="",  # Sera rempli par l'agent
        user_context=analysis_request.user_context,
        additional_inputs=analysis_request.additional_inputs,
        agent_id=agent.id,
        folder_id=folder_id
    )
    
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    
    # Lancer l'analyse en arrière-plan
    background_tasks.add_task(
        run_agent_analysis_background,
        analysis.id,
        agent.openai_assistant_id,
        analysis_request.agent_type.value,
        analysis_request.user_context or "",
        analysis_request.additional_inputs or "",
        db
    )
    
    return AgentAnalysisResponse(
        id=analysis.id,
        title=analysis.title,
        agent_type=analysis.agent_type,
        content=analysis.content,
        summary=analysis.summary,
        key_insights=analysis.key_insights,
        recommendations=analysis.recommendations,
        confidence_score=analysis.confidence_score,
        user_context=analysis.user_context,
        additional_inputs=analysis.additional_inputs,
        agent_id=analysis.agent_id,
        folder_id=analysis.folder_id,
        openai_thread_id=analysis.openai_thread_id,
        openai_run_id=analysis.openai_run_id,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
        agent_name=agent.name,
        folder_name=folder.name
    )


def run_agent_analysis_background(
    analysis_id: int,
    assistant_id: str,
    agent_type: str,
    context: str,
    additional_inputs: str,
    db: Session
):
    """Lance l'analyse en arrière-plan."""
    try:
        # Récupérer l'analyse
        analysis = db.query(AgentAnalysis).filter(AgentAnalysis.id == analysis_id).first()
        if not analysis:
            return
        
        # Lancer l'analyse avec l'agent
        result = asyncio.run(openai_agents_service.run_agent_analysis(
            agent_type,
            assistant_id,
            context,
            additional_inputs
        ))
        
        if result['status'] == 'completed':
            # Mettre à jour l'analyse avec les résultats
            analysis.content = result['content']
            analysis.openai_thread_id = result['thread_id']
            analysis.openai_run_id = result['run_id']
            
            # Extraire les insights et recommandations du contenu
            # (simplifié - en production, on pourrait utiliser un parsing plus sophistiqué)
            analysis.summary = result['content'][:500] + "..." if len(result['content']) > 500 else result['content']
            
            db.commit()
        else:
            # Marquer comme échoué
            analysis.content = f"Erreur: {result.get('error', 'Analyse échouée')}"
            db.commit()
            
    except Exception as e:
        # Marquer comme échoué
        analysis = db.query(AgentAnalysis).filter(AgentAnalysis.id == analysis_id).first()
        if analysis:
            analysis.content = f"Erreur lors de l'analyse: {str(e)}"
            db.commit()


@router.get("/folders/{folder_id}/analyses", response_model=List[AgentAnalysisResponse])
async def get_folder_analyses(
    folder_id: int,
    agent_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère les analyses d'un dossier."""
    # Vérifier que le dossier appartient à l'organisation
    folder = db.query(Folder).join(Fund).filter(
        Folder.id == folder_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not folder:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Dossier non trouvé"
        )
    
    query = db.query(AgentAnalysis).filter(AgentAnalysis.folder_id == folder_id)
    
    if agent_type:
        query = query.filter(AgentAnalysis.agent_type == agent_type)
    
    analyses = query.offset(skip).limit(limit).all()
    
    return [
        AgentAnalysisResponse(
            id=analysis.id,
            title=analysis.title,
            agent_type=analysis.agent_type,
            content=analysis.content,
            summary=analysis.summary,
            key_insights=analysis.key_insights,
            recommendations=analysis.recommendations,
            confidence_score=analysis.confidence_score,
            user_context=analysis.user_context,
            additional_inputs=analysis.additional_inputs,
            agent_id=analysis.agent_id,
            folder_id=analysis.folder_id,
            openai_thread_id=analysis.openai_thread_id,
            openai_run_id=analysis.openai_run_id,
            created_at=analysis.created_at,
            updated_at=analysis.updated_at,
            agent_name=analysis.agent.name if analysis.agent else None,
            folder_name=folder.name
        )
        for analysis in analyses
    ]


@router.get("/analyses/{analysis_id}", response_model=AgentAnalysisWithConversations)
async def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère une analyse spécifique avec ses conversations."""
    # Vérifier que l'analyse appartient à l'organisation
    analysis = db.query(AgentAnalysis).join(Folder).join(Fund).filter(
        AgentAnalysis.id == analysis_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analyse non trouvée"
        )
    
    # Récupérer les conversations
    conversations = db.query(AnalysisConversation).filter(
        AnalysisConversation.analysis_id == analysis_id
    ).all()
    
    return AgentAnalysisWithConversations(
        id=analysis.id,
        title=analysis.title,
        agent_type=analysis.agent_type,
        content=analysis.content,
        summary=analysis.summary,
        key_insights=analysis.key_insights,
        recommendations=analysis.recommendations,
        confidence_score=analysis.confidence_score,
        user_context=analysis.user_context,
        additional_inputs=analysis.additional_inputs,
        agent_id=analysis.agent_id,
        folder_id=analysis.folder_id,
        openai_thread_id=analysis.openai_thread_id,
        openai_run_id=analysis.openai_run_id,
        created_at=analysis.created_at,
        updated_at=analysis.updated_at,
        agent_name=analysis.agent.name if analysis.agent else None,
        folder_name=analysis.folder.name if analysis.folder else None,
        conversations=[
            AnalysisConversationResponse(
                id=conv.id,
                title=conv.title,
                messages=conv.messages,
                analysis_id=conv.analysis_id,
                openai_thread_id=conv.openai_thread_id,
                created_by=conv.created_by,
                created_at=conv.created_at,
                updated_at=conv.updated_at,
                last_message_at=conv.last_message_at,
                analysis_title=analysis.title,
                agent_type=analysis.agent_type
            )
            for conv in conversations
        ]
    )


@router.post("/analyses/{analysis_id}/conversations", response_model=AnalysisConversationResponse)
async def create_conversation(
    analysis_id: int,
    conversation_data: AnalysisConversationCreate,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Crée une nouvelle conversation autour d'une analyse."""
    # Vérifier que l'analyse appartient à l'organisation
    analysis = db.query(AgentAnalysis).join(Folder).join(Fund).filter(
        AgentAnalysis.id == analysis_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Analyse non trouvée"
        )
    
    # Créer la conversation
    conversation = AnalysisConversation(
        title=conversation_data.title,
        messages=conversation_data.messages,
        openai_thread_id=conversation_data.openai_thread_id,
        analysis_id=analysis_id,
        created_by=conversation_data.created_by
    )
    
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    
    return AnalysisConversationResponse(
        id=conversation.id,
        title=conversation.title,
        messages=conversation.messages,
        analysis_id=conversation.analysis_id,
        openai_thread_id=conversation.openai_thread_id,
        created_by=conversation.created_by,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        last_message_at=conversation.last_message_at,
        analysis_title=analysis.title,
        agent_type=analysis.agent_type
    )


@router.post("/conversations/{conversation_id}/messages", response_model=ConversationMessageResponse)
async def send_message(
    conversation_id: int,
    message_data: ConversationMessageRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Envoie un message dans une conversation."""
    # Vérifier que la conversation appartient à l'organisation
    conversation = db.query(AnalysisConversation).join(AgentAnalysis).join(Folder).join(Fund).filter(
        AnalysisConversation.id == conversation_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation non trouvée"
        )
    
    # Créer le message utilisateur
    user_message = ConversationMessage(
        content=message_data.content,
        role="user",
        conversation_id=conversation_id,
        sent_by=message_data.sent_by
    )
    
    db.add(user_message)
    
    # Mettre à jour la conversation
    conversation.messages.append({
        "role": "user",
        "content": message_data.content,
        "timestamp": datetime.utcnow().isoformat()
    })
    conversation.last_message_at = datetime.utcnow()
    
    db.commit()
    db.refresh(user_message)
    
    # Lancer la réponse de l'agent en arrière-plan
    background_tasks.add_task(
        generate_agent_response,
        conversation_id,
        conversation.openai_thread_id,
        message_data.content,
        db
    )
    
    return ConversationMessageResponse(
        id=user_message.id,
        content=user_message.content,
        role=user_message.role,
        is_ai_generated=user_message.is_ai_generated,
        model_used=user_message.model_used,
        tokens_used=user_message.tokens_used,
        conversation_id=user_message.conversation_id,
        sent_by=user_message.sent_by,
        created_at=user_message.created_at
    )


def generate_agent_response(
    conversation_id: int,
    thread_id: str,
    user_message: str,
    db: Session
):
    """Génère une réponse de l'agent."""
    try:
        # Continuer la conversation avec l'agent
        result = asyncio.run(openai_agents_service.continue_conversation(thread_id, user_message))
        
        if result['status'] == 'completed':
            # Créer le message de l'agent
            agent_message = ConversationMessage(
                content=result['content'],
                role="assistant",
                is_ai_generated=True,
                conversation_id=conversation_id,
                sent_by="AI Agent"
            )
            
            db.add(agent_message)
            
            # Mettre à jour la conversation
            conversation = db.query(AnalysisConversation).filter(
                AnalysisConversation.id == conversation_id
            ).first()
            
            if conversation:
                conversation.messages.append({
                    "role": "assistant",
                    "content": result['content'],
                    "timestamp": datetime.utcnow().isoformat()
                })
                conversation.last_message_at = datetime.utcnow()
            
            db.commit()
            
    except Exception as e:
        print(f"Erreur lors de la génération de la réponse: {e}")


@router.get("/conversations/{conversation_id}/messages", response_model=List[ConversationMessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_organization: Organization = Depends(get_current_organization)
):
    """Récupère les messages d'une conversation."""
    # Vérifier que la conversation appartient à l'organisation
    conversation = db.query(AnalysisConversation).join(AgentAnalysis).join(Folder).join(Fund).filter(
        AnalysisConversation.id == conversation_id,
        Fund.organization_id == current_organization.id
    ).first()
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation non trouvée"
        )
    
    messages = db.query(ConversationMessage).filter(
        ConversationMessage.conversation_id == conversation_id
    ).offset(skip).limit(limit).all()
    
    return [
        ConversationMessageResponse(
            id=message.id,
            content=message.content,
            role=message.role,
            is_ai_generated=message.is_ai_generated,
            model_used=message.model_used,
            tokens_used=message.tokens_used,
            conversation_id=message.conversation_id,
            sent_by=message.sent_by,
            created_at=message.created_at
        )
        for message in messages
    ]

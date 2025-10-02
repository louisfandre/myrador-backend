"""
Schémas Pydantic pour les agents d'analyse IA.
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from app.models.agent import AgentType


class AgentBase(BaseModel):
    name: str
    agent_type: AgentType
    model: str = "gpt-4o"
    temperature: str = "0.1"
    max_tokens: int = 4000


class AgentCreate(AgentBase):
    folder_id: int


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    status: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[str] = None
    max_tokens: Optional[int] = None


class AgentResponse(AgentBase):
    id: int
    status: str
    openai_assistant_id: Optional[str] = None
    openai_vector_store_id: Optional[str] = None
    folder_id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    tools: Optional[List[Dict[str, Any]]] = []
    instructions: Optional[str] = None
    is_active: Optional[bool] = True
    
    class Config:
        from_attributes = True


class AgentAnalysisBase(BaseModel):
    title: str
    agent_type: AgentType
    content: str
    summary: Optional[str] = None
    key_insights: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    confidence_score: Optional[str] = None
    user_context: Optional[str] = None
    additional_inputs: Optional[str] = None


class AgentAnalysisCreate(AgentAnalysisBase):
    agent_id: int
    folder_id: int


class AgentAnalysisUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    summary: Optional[str] = None
    key_insights: Optional[List[str]] = None
    recommendations: Optional[List[str]] = None
    confidence_score: Optional[str] = None


class AgentAnalysisResponse(AgentAnalysisBase):
    id: int
    agent_id: int
    folder_id: int
    openai_thread_id: Optional[str] = None
    openai_run_id: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    # Related data
    agent_name: Optional[str] = None
    folder_name: Optional[str] = None
    
    class Config:
        from_attributes = True


class ConversationMessageBase(BaseModel):
    content: str
    role: str = Field(..., pattern="^(user|assistant)$")
    is_ai_generated: bool = False
    model_used: Optional[str] = None
    tokens_used: Optional[int] = None


class ConversationMessageCreate(ConversationMessageBase):
    conversation_id: int
    sent_by: str


class ConversationMessageResponse(ConversationMessageBase):
    id: int
    conversation_id: int
    sent_by: str
    created_at: datetime
    
    class Config:
        from_attributes = True


class AnalysisConversationBase(BaseModel):
    title: str
    messages: List[Dict[str, Any]] = []


class AnalysisConversationCreate(AnalysisConversationBase):
    analysis_id: int
    openai_thread_id: str
    created_by: str


class AnalysisConversationUpdate(BaseModel):
    title: Optional[str] = None
    messages: Optional[List[Dict[str, Any]]] = None


class AnalysisConversationResponse(AnalysisConversationBase):
    id: int
    analysis_id: int
    openai_thread_id: str
    created_by: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_message_at: Optional[datetime] = None
    
    # Related data
    analysis_title: Optional[str] = None
    agent_type: Optional[AgentType] = None
    
    class Config:
        from_attributes = True


class AgentAnalysisRequest(BaseModel):
    """Schéma pour demander une nouvelle analyse d'agent."""
    agent_type: AgentType
    title: str
    user_context: Optional[str] = None
    additional_inputs: Optional[str] = None


class ConversationMessageRequest(BaseModel):
    """Schéma pour envoyer un message dans une conversation."""
    content: str
    sent_by: str


class AgentAnalysisWithConversations(AgentAnalysisResponse):
    """Schéma pour une analyse avec ses conversations."""
    conversations: List[AnalysisConversationResponse] = []

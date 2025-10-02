"""
Modèles pour les agents d'analyse IA spécialisés.
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum
from app.core.database import Base


class AgentType(str, enum.Enum):
    """Types d'agents spécialisés."""
    MARKET_ANALYST = "market_analyst"
    VALUATION_ANALYST = "valuation_analyst"
    FINANCIAL_ANALYST = "financial_analyst"
    CONVERSATION_AGENT = "conversation_agent"


class AgentStatus(str, enum.Enum):
    """Statut des agents."""
    ACTIVE = "active"
    INACTIVE = "inactive"
    ERROR = "error"


class Agent(Base):
    """Modèle pour les agents d'analyse IA."""
    
    __tablename__ = "agents"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    agent_type = Column(String(50), nullable=False)
    status = Column(String(20), default="ACTIVE")
    
    # OpenAI configuration
    openai_assistant_id = Column(String(100), nullable=True)
    openai_vector_store_id = Column(String(100), nullable=True)
    
    # Agent configuration
    model = Column(String(50), nullable=False, default="gpt-4o")
    temperature = Column(String(10), nullable=False, default="0.1")
    max_tokens = Column(Integer, nullable=False, default=4000)
    tools = Column(JSON, nullable=True, default=[])
    instructions = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Folder relationship
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    folder = relationship("Folder", back_populates="agents")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Agent(id={self.id}, name='{self.name}', type='{self.agent_type}')>"


class AgentAnalysis(Base):
    """Modèle pour les analyses générées par les agents."""
    
    __tablename__ = "agent_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    agent_type = Column(String(50), nullable=False)
    
    # Analysis content
    content = Column(Text, nullable=False)
    summary = Column(Text, nullable=True)
    key_insights = Column(JSON, nullable=True)  # JSON array of key insights
    recommendations = Column(JSON, nullable=True)  # JSON array of recommendations
    confidence_score = Column(String(10), nullable=True)
    
    # Context and inputs
    user_context = Column(Text, nullable=True)
    additional_inputs = Column(Text, nullable=True)
    
    # OpenAI information
    openai_thread_id = Column(String(100), nullable=True)
    openai_run_id = Column(String(100), nullable=True)
    
    # Agent relationship
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False)
    agent = relationship("Agent")
    
    # Folder relationship
    folder_id = Column(Integer, ForeignKey("folders.id"), nullable=False)
    folder = relationship("Folder", back_populates="agent_analyses")
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Conversation relationship
    conversations = relationship("AnalysisConversation", back_populates="analysis", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<AgentAnalysis(id={self.id}, title='{self.title}', agent_type='{self.agent_type}')>"


class AnalysisConversation(Base):
    """Modèle pour les conversations autour des analyses."""
    
    __tablename__ = "analysis_conversations"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    
    # Conversation content
    messages = Column(JSON, nullable=False)  # JSON array of messages
    
    # OpenAI information
    openai_thread_id = Column(String(100), nullable=False)
    
    # Analysis relationship
    analysis_id = Column(Integer, ForeignKey("agent_analyses.id"), nullable=False)
    analysis = relationship("AgentAnalysis", back_populates="conversations")
    
    # User who created the conversation
    created_by = Column(String(100), nullable=False)  # User email
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_message_at = Column(DateTime(timezone=True), nullable=True)
    
    # Messages relationship
    messages = relationship("ConversationMessage", back_populates="conversation", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<AnalysisConversation(id={self.id}, title='{self.title}')>"


class ConversationMessage(Base):
    """Modèle pour les messages individuels dans une conversation."""
    
    __tablename__ = "conversation_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    role = Column(String(20), nullable=False)  # 'user' or 'assistant'
    
    # Message metadata
    is_ai_generated = Column(Boolean, default=False)
    model_used = Column(String(50), nullable=True)
    tokens_used = Column(Integer, nullable=True)
    
    # Conversation relationship
    conversation_id = Column(Integer, ForeignKey("analysis_conversations.id"), nullable=False)
    conversation = relationship("AnalysisConversation", back_populates="messages")
    
    # User who sent the message
    sent_by = Column(String(100), nullable=False)  # User email
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<ConversationMessage(id={self.id}, role='{self.role}')>"

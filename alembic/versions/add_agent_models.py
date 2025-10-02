"""Add agent models

Revision ID: add_agent_models
Revises: a289363b2291
Create Date: 2024-01-15 10:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = 'add_agent_models'
down_revision = 'a289363b2291'
branch_labels = None
depends_on = None


def upgrade():
    # Create agents table
    op.create_table('agents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=255), nullable=False),
        sa.Column('agent_type', sa.Enum('market_analyst', 'valuation_analyst', 'financial_analyst', 'conversation_agent', name='agenttype'), nullable=False),
        sa.Column('status', sa.Enum('active', 'inactive', 'error', name='agentstatus'), nullable=True),
        sa.Column('openai_assistant_id', sa.String(length=100), nullable=True),
        sa.Column('openai_vector_store_id', sa.String(length=100), nullable=True),
        sa.Column('model', sa.String(length=50), nullable=False),
        sa.Column('temperature', sa.String(length=10), nullable=False),
        sa.Column('max_tokens', sa.Integer(), nullable=False),
        sa.Column('folder_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['folder_id'], ['folders.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agents_id'), 'agents', ['id'], unique=False)

    # Create agent_analyses table
    op.create_table('agent_analyses',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('agent_type', sa.Enum('market_analyst', 'valuation_analyst', 'financial_analyst', 'conversation_agent', name='agenttype'), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('key_insights', sa.JSON(), nullable=True),
        sa.Column('recommendations', sa.JSON(), nullable=True),
        sa.Column('confidence_score', sa.String(length=10), nullable=True),
        sa.Column('user_context', sa.Text(), nullable=True),
        sa.Column('additional_inputs', sa.Text(), nullable=True),
        sa.Column('openai_thread_id', sa.String(length=100), nullable=True),
        sa.Column('openai_run_id', sa.String(length=100), nullable=True),
        sa.Column('agent_id', sa.Integer(), nullable=False),
        sa.Column('folder_id', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['agent_id'], ['agents.id'], ),
        sa.ForeignKeyConstraint(['folder_id'], ['folders.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_agent_analyses_id'), 'agent_analyses', ['id'], unique=False)

    # Create analysis_conversations table
    op.create_table('analysis_conversations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(length=255), nullable=False),
        sa.Column('messages', sa.JSON(), nullable=False),
        sa.Column('openai_thread_id', sa.String(length=100), nullable=False),
        sa.Column('analysis_id', sa.Integer(), nullable=False),
        sa.Column('created_by', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_message_at', sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(['analysis_id'], ['agent_analyses.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_analysis_conversations_id'), 'analysis_conversations', ['id'], unique=False)

    # Create conversation_messages table
    op.create_table('conversation_messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('role', sa.String(length=20), nullable=False),
        sa.Column('is_ai_generated', sa.Boolean(), nullable=True),
        sa.Column('model_used', sa.String(length=50), nullable=True),
        sa.Column('tokens_used', sa.Integer(), nullable=True),
        sa.Column('conversation_id', sa.Integer(), nullable=False),
        sa.Column('sent_by', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.ForeignKeyConstraint(['conversation_id'], ['analysis_conversations.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_conversation_messages_id'), 'conversation_messages', ['id'], unique=False)


def downgrade():
    # Drop tables in reverse order
    op.drop_index(op.f('ix_conversation_messages_id'), table_name='conversation_messages')
    op.drop_table('conversation_messages')
    
    op.drop_index(op.f('ix_analysis_conversations_id'), table_name='analysis_conversations')
    op.drop_table('analysis_conversations')
    
    op.drop_index(op.f('ix_agent_analyses_id'), table_name='agent_analyses')
    op.drop_table('agent_analyses')
    
    op.drop_index(op.f('ix_agents_id'), table_name='agents')
    op.drop_table('agents')
    
    # Drop enums
    op.execute('DROP TYPE IF EXISTS agentstatus')
    op.execute('DROP TYPE IF EXISTS agenttype')
